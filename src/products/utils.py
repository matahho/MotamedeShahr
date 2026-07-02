from django.db.models import Max, Q

from products.models import LeafProductMatch, Product, ProductImage
from questionnaires.models import Answer, QuestionnaireNode

NUMBER_OF_RESULTS = 3


def _attach_images(products):
    product_ids = [p.pk for p in products]
    images_map: dict[int, list] = {}
    for img in ProductImage.objects.filter(product_id__in=product_ids).order_by('order'):
        images_map.setdefault(img.product_id, []).append(img)
    for product in products:
        product._prefetched_images = images_map.get(product.pk, [])


def rank_leaf_products(leaf_node, selected_option_ids, search_query=''):
    """Rank products matched to a leaf node for the given selected options.

    Returns (products, has_filters, ranked_ids). ``products`` is a list of at
    most NUMBER_OF_RESULTS available Products ordered by match priority, each
    with ``_prefetched_images`` attached.
    """
    ranked_ids = []
    if leaf_node is not None and selected_option_ids:
        ranked_ids = list(
            LeafProductMatch.objects.filter(
                node=leaf_node,
                option_id__in=selected_option_ids,
            )
            .values('product_id')
            .annotate(best=Max('priority'))
            .order_by('-best', 'product_id')
            .values_list('product_id', flat=True)
        )

    has_filters = bool(ranked_ids)
    if not ranked_ids:
        return [], has_filters, ranked_ids

    products_qs = Product.objects.filter(id__in=ranked_ids, is_available=True)
    if search_query:
        products_qs = products_qs.filter(Q(title__icontains=search_query) | Q(description__icontains=search_query))

    order_index = {pid: idx for idx, pid in enumerate(ranked_ids)}
    products = sorted(products_qs, key=lambda p: order_index.get(p.id, 0))[:NUMBER_OF_RESULTS]
    _attach_images(products)
    return products, has_filters, ranked_ids


def get_session_products(session, search_query=''):
    leaf_node = session.current_node
    selected_option_ids = []
    if leaf_node is not None:
        answer = (
            Answer.objects.filter(session=session, question_id=leaf_node.question_id)
            .prefetch_related('selected_options')
            .first()
        )
        if answer is not None:
            selected_option_ids = list(answer.selected_options.values_list('id', flat=True))
    return rank_leaf_products(leaf_node, selected_option_ids, search_query)


def answered_node_ids(session):
    """Ordered node ids that have a saved answer for this session.

    Primarily ``node_history``. Legacy fallback: if the current node carries a
    saved Answer but is absent from history (older sessions written before the
    leaf was recorded), append it so the leaf is not lost.
    """
    ids = list(session.node_history or [])
    cur = session.current_node_id
    if cur and cur not in ids:
        node = session.current_node
        if node and Answer.objects.filter(session=session, question_id=node.question_id).exists():
            ids.append(cur)
    return ids


def ordered_answers(session):
    """Return the session's answers in the order the questions were reached.

    Used for read-only display (e.g. the product detail page). Falls back to
    appending any answer not tied to a node in the recorded path.
    """
    node_ids = answered_node_ids(session)
    node_map = {n.id: n for n in QuestionnaireNode.objects.filter(id__in=node_ids).only('id', 'question_id')}
    answers = {
        a.question_id: a for a in session.answers.select_related('question').prefetch_related('selected_options')
    }

    ordered = []
    seen = set()
    for node_id in node_ids:
        node = node_map.get(node_id)
        if node is None:
            continue
        answer = answers.get(node.question_id)
        if answer is not None and answer.id not in seen:
            ordered.append(answer)
            seen.add(answer.id)
    for answer in answers.values():
        if answer.id not in seen:
            ordered.append(answer)
            seen.add(answer.id)
    return ordered


def build_qa_blocks(session, node_ids):
    """Build ordered editable-question blocks from a list of node ids.

    Each block: ``{node, question, options, selected_ids, active}`` where
    ``options`` is every option of the question (ordered by id) and
    ``selected_ids`` is the set of currently-chosen option ids.
    """
    nodes = (
        QuestionnaireNode.objects.filter(id__in=node_ids)
        .select_related('question')
        .prefetch_related('question__options')
    )
    node_map = {n.id: n for n in nodes}

    answers = {a.question_id: a for a in Answer.objects.filter(session=session).prefetch_related('selected_options')}

    blocks = []
    for node_id in node_ids:
        node = node_map.get(node_id)
        if node is None:
            continue
        answer = answers.get(node.question_id)
        selected_ids = set(answer.selected_options.values_list('id', flat=True)) if answer is not None else set()
        blocks.append(
            {
                'node': node,
                'question': node.question,
                'options': list(node.question.options.order_by('id')),
                'selected_ids': selected_ids,
                'active': False,
            }
        )
    return blocks

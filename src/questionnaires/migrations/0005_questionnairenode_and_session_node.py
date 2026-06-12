import django.db.models.deletion
from django.db import migrations, models


def migrate_branches_to_nodes(apps, schema_editor):
    """Walk the existing QuestionBranch graph and produce QuestionnaireNode rows.

    Strategy: for each questionnaire, find its root question (one that no branch
    points to), create a root node, then BFS through branches. If a question is
    reachable through multiple branches, we create distinct nodes per path
    (cloning the path).
    """
    Questionnaire = apps.get_model('questionnaires', 'Questionnaire')
    Question = apps.get_model('questionnaires', 'Question')
    QuestionBranch = apps.get_model('questionnaires', 'QuestionBranch')
    QuestionnaireNode = apps.get_model('questionnaires', 'QuestionnaireNode')
    QuestionnaireSession = apps.get_model('questionnaires', 'QuestionnaireSession')

    for q in Questionnaire.objects.all():
        all_q_ids = set(q.questions.values_list('id', flat=True))
        pointed_to = set(
            QuestionBranch.objects.filter(next_question_id__in=all_q_ids).values_list('next_question_id', flat=True)
        )
        root_q_ids = all_q_ids - pointed_to
        # Take the lowest-id root question (deterministic)
        root_q = Question.objects.filter(id__in=root_q_ids).order_by('id').first()
        if not root_q:
            continue

        root_node = QuestionnaireNode.objects.create(
            questionnaire=q,
            question=root_q,
            parent=None,
            priority=0,
        )

        # BFS: walk all reachable nodes; clone questions if revisited via another path
        queue = [(root_node, root_q)]
        while queue:
            current_node, current_q = queue.pop(0)
            for branch in QuestionBranch.objects.filter(question=current_q):
                if branch.next_question is None:
                    continue  # leaf branch — nothing to materialize
                child_node = QuestionnaireNode.objects.create(
                    questionnaire=q,
                    question=branch.next_question,
                    parent=current_node,
                    priority=branch.priority,
                )
                child_node.required_options.set(branch.required_options.all())
                queue.append((child_node, branch.next_question))

    # Sessions: try to preserve where users were standing.
    # Map current_question to the first node referencing that question in the same questionnaire.
    for session in QuestionnaireSession.objects.all():
        if session.current_question_id:
            match = (
                QuestionnaireNode.objects.filter(
                    questionnaire_id=session.questionnaire_id,
                    question_id=session.current_question_id,
                )
                .order_by('id')
                .first()
            )
            if match:
                session.current_node_id = match.id
        # Translate question_history (best-effort): first node found per question
        if session.question_history:
            new_history = []
            for qid in session.question_history:
                match = (
                    QuestionnaireNode.objects.filter(
                        questionnaire_id=session.questionnaire_id,
                        question_id=qid,
                    )
                    .order_by('id')
                    .first()
                )
                if match:
                    new_history.append(match.id)
            session.node_history = new_history
        session.save()


def noop_reverse(apps, schema_editor):
    # Irreversible — we'd lose path information
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('questionnaires', '0004_rename_value_questionoption_text_and_more'),
    ]

    operations = [
        # 1. Create QuestionnaireNode (empty M2M for required_options)
        migrations.CreateModel(
            name='QuestionnaireNode',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                (
                    'priority',
                    models.IntegerField(
                        default=0,
                        help_text='Higher value = chosen first when multiple sibling nodes match.',
                    ),
                ),
                (
                    'parent',
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='children',
                        to='questionnaires.questionnairenode',
                        help_text='null = root node of the questionnaire.',
                    ),
                ),
                (
                    'question',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='node_instances',
                        to='questionnaires.question',
                    ),
                ),
                (
                    'questionnaire',
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name='nodes',
                        to='questionnaires.questionnaire',
                    ),
                ),
                (
                    'required_options',
                    models.ManyToManyField(
                        blank=True,
                        related_name='node_edges',
                        to='questionnaires.questionoption',
                        help_text="Options of the PARENT's question that must all be selected to reach this node.",
                    ),
                ),
            ],
            options={'ordering': ['-priority']},
        ),
        # 2. Add new session fields (keep old ones alongside until data migration runs)
        migrations.AddField(
            model_name='questionnairesession',
            name='current_node',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='active_sessions',
                to='questionnaires.questionnairenode',
            ),
        ),
        migrations.AddField(
            model_name='questionnairesession',
            name='node_history',
            field=models.JSONField(
                default=list,
                help_text='Ordered list of QuestionnaireNode IDs already answered, used for Back navigation.',
            ),
        ),
        # 3. Move data: branches -> nodes, current_question -> current_node
        migrations.RunPython(migrate_branches_to_nodes, noop_reverse),
        # 4. Drop the old session fields
        migrations.RemoveField(
            model_name='questionnairesession',
            name='current_question',
        ),
        migrations.RemoveField(
            model_name='questionnairesession',
            name='question_history',
        ),
        # 5. Drop QuestionOption.next_question if it still exists (was already removed earlier? Safety: skip if absent)
        # 6. Drop QuestionBranch
        migrations.DeleteModel(name='QuestionBranch'),
    ]

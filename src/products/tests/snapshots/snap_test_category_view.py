# -*- coding: utf-8 -*-
# snapshottest: v1 - https://goo.gl/zC4yUc
from __future__ import unicode_literals

from snapshottest import Snapshot

snapshots = Snapshot()

snapshots['TestCategoryView.test_categoryWithoutAnyQuestionnaire_categoryQuestionnaireCalled_notFoundReturned 1'] = (
    b'{"status": "error", "error": "No questionnaire available for this category"}'
)

# -*- coding: utf-8 -*-
# snapshottest: v1 - https://goo.gl/zC4yUc
from __future__ import unicode_literals

from snapshottest import Snapshot

snapshots = Snapshot()

snapshots['TestProductReviewView.test_authenticatedUserWithExistingReview_sendsDeleteRequest_responseIsJsonOk 1'] = (
    b'{"status": "ok"}'
)

snapshots[
    'TestProductReviewView.test_authenticatedUserWithExistingReview_sendsInvalidRatingInPatchRequest_400WithErrorIsReturned 1'
] = b'{"error": "invalid rating"}'

snapshots[
    'TestProductReviewView.test_authenticatedUserWithExistingReview_sendsMalformedJsonInPatchRequest_400WithErrorIsReturned 1'
] = b'{"error": "invalid json"}'

snapshots[
    'TestProductReviewView.test_authenticatedUserWithExistingReview_sendsValidPatchRequest_responseIsJsonOk 1'
] = b'{"status": "ok"}'

snapshots['TestProductReviewView.test_authenticatedUserWithNoExistingReview_sendsDeleteRequest_404IsReturned 1'] = (
    b'\n<!doctype html>\n<html lang="en">\n<head>\n  <title>Not Found</title>\n</head>\n<body>\n  <h1>Not Found</h1><p>The requested resource was not found on this server.</p>\n</body>\n</html>\n'
)

snapshots['TestProductReviewView.test_authenticatedUserWithNoExistingReview_sendsEditRequest_404IsReturned 1'] = (
    b'\n<!doctype html>\n<html lang="en">\n<head>\n  <title>Not Found</title>\n</head>\n<body>\n  <h1>Not Found</h1><p>The requested resource was not found on this server.</p>\n</body>\n</html>\n'
)

snapshots['TestProductReviewView.test_productDoesNotExist_authenticatedUserSubmitsReview_404IsReturned 1'] = (
    b'\n<!doctype html>\n<html lang="en">\n<head>\n  <title>Not Found</title>\n</head>\n<body>\n  <h1>Not Found</h1><p>The requested resource was not found on this server.</p>\n</body>\n</html>\n'
)

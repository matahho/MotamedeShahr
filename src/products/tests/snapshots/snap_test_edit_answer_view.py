# -*- coding: utf-8 -*-
# snapshottest: v1 - https://goo.gl/zC4yUc
from __future__ import unicode_literals

from snapshottest import Snapshot

snapshots = Snapshot()

snapshots['TestEditablePartialsRendering.test_editableQuestionBlock_rendered_matchesSnapshot 1'] = '''
<div class="sidebar-answer sidebar-answer--editable sidebar-answer--active"
     data-node-id="49"
     data-question-id="48"
     data-question-type="single_choice">

    <div class="sidebar-q-row">
        <span class="sidebar-q-num"></span>
        <span class="sidebar-q-text">Q2</span>
    </div>

    <div class="sidebar-options-edit">
        
        <label class="option-card option-card--compact option-card--selected"
               data-option-id="94">
            
            <input type="radio"
                   name="edit_q_49"
                   value="94"
                   class="option-input"
                   checked>
            
            <span class="option-radio-dot"></span>
            <span class="option-value">b1</span>
        </label>
        
        <label class="option-card option-card--compact"
               data-option-id="95">
            
            <input type="radio"
                   name="edit_q_49"
                   value="95"
                   class="option-input"
                   >
            
            <span class="option-radio-dot"></span>
            <span class="option-value">b2</span>
        </label>
        
    </div>

    
</div>
'''

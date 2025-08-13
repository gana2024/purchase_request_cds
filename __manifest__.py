# -*- coding: utf-8 -*-
{
    'name': "Purchase Request System ",
    'summary': """
    """,
    'description': """
    """,
    'author': "CDS Solutions SRL",
    'website': "https://www.cdsegypt.com",
    'contributors': [
        'Ramadan Khalil <rkhalil1990@gmail.com>',
    ],
    'version': '0.1',
    'depends': ['base', 'purchase', "mail",'product','hr'],
    'data': [
         'security/groups.xml',
         #'security/ir_rule.xml',
         'security/ir.model.access.csv',
        'data/sequence.xml',
        'views/purchase_request_views.xml',
        'views/menu.xml',
        'wizard/purchase_request_justification_wizard.xml',
        'views/smart_buttons.xml',
        'wizard/purchase_request_reject_wizard.xml',

    ],
    'license': 'OPL-1',
    "pre_init_hook": None,
    "post_init_hook": None,
}

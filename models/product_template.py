# -*- coding: utf-8 -*-

##############################################################################
#    Copyright (c) 2021 CDS Solutions SRL. (http://cdsegypt.com)
#    Maintainer: Eng.Ramadan Khalil (<ramadan.khalil@cdsegypt.com>)
#    It is forbidden to publish, distribute, sublicense, or sell copies
#    of the Software or modified copies of the Software.
##############################################################################

from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    preferred_supplier_ids = fields.Many2many(
        'res.partner',
        'product_preferred_supplier_rel',
        'product_id',
        'supplier_id',
        string='Preferred Suppliers',
    )
    last_purchase_price=fields.Float(string="Last Purchase Price")
    standard_lead_time=fields.Integer(string="Standard Lead Time")

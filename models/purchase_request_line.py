# -*- coding: utf-8 -*-

##############################################################################
#    Copyright (c) 2021 CDS Solutions SRL. (http://cdsegypt.com)
#    Maintainer: Eng.Ramadan Khalil (<ramadan.khalil@cdsegypt.com>)
#    It is forbidden to publish, distribute, sublicense, or sell copies
#    of the Software or modified copies of the Software.
##############################################################################

from odoo import api, fields, models, _
from odoo.exceptions import ValidationError
from datetime import datetime, date


class PurchaseRequestLine(models.Model):
    _name = 'purchase.request.line'
    _description = 'Purchase Request Line'

    product_id = fields.Many2one('product.product', string="Product", required=True)
    description = fields.Text(string="Description")
    quantity = fields.Float(string="Quantity", default=1.0, required=True)
    uom_id = fields.Many2one('uom.uom', string="Unit of Measure", required=True)
    estimated_price = fields.Float(string="Estimated Price")
    line_total = fields.Float(string="Line Total", compute='_compute_line_total', store=True)
    supplier_id = fields.Many2one('res.partner', string="Supplier")
    request_id = fields.Many2one('purchase.request', string="Request Reference", ondelete='cascade' )

    @api.depends('quantity', 'estimated_price')
    def _compute_line_total(self):
        for rec in self:
            rec.line_total = rec.quantity * rec.estimated_price

    @api.onchange('product_id')
    def _onchange_product_id(self):
        for rec in self:
            if rec.product_id:
                rec.description = rec.product_id.display_name
                rec.uom_id = rec.product_id.uom_po_id.id or rec.product_id.uom_id.id
                rec.estimated_price = rec.product_id.standard_price
                preferred = rec.product_id.product_tmpl_id.preferred_supplier_ids[:1]
                if preferred:
                    rec.supplier_id = preferred.id
                elif rec.product_id.seller_ids:
                    rec.supplier_id = rec.product_id.seller_ids[0].partner_id.id

    @api.constrains('quantity')
    def _check_quantity_positive(self):
        for rec in self:
            if rec.quantity <= 0:
                raise ValidationError("Quantity must be greater than 0.")

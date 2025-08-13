# -*- coding: utf-8 -*-

##############################################################################
#    Copyright (c) 2021 CDS Solutions SRL. (https://cdsegypt.com)
#    Maintainer: Eng.Ramadan Khalil (<ramadan.khalil@cdsegypt.com>)
#    It is forbidden to publish, distribute, sublicense, or sell copies
#    of the Software or modified copies of the Software.
##############################################################################




from odoo import models, fields, _
from odoo.exceptions import UserError

class PurchaseRequestJustificationWizard(models.TransientModel):
    _name = 'purchase.request.justification.wizard'
    _description = 'Justification Wizard for Purchase Request'

    justification = fields.Text(string="Justification", required=True)
    request_id = fields.Many2one('purchase.request', required=True)

    def action_confirm(self):
        self.ensure_one()

        if not self.justification:
            raise UserError(_("Please enter a justification."))

        req = self.request_id
        req.justification = self.justification
        req.state = 'submitted'

        req.message_post(body=_(
            "Purchase Request %s submitted with justification by %s."
        ) % (req.name, self.env.user.name))

        return {'type': 'ir.actions.act_window_close'}

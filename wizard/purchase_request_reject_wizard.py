# -*- coding: utf-8 -*-

from odoo import models, fields, _
from odoo.exceptions import UserError


class PurchaseRequestRejectWizard(models.TransientModel):
    _name = 'purchase.request.reject.wizard'
    _description = 'Reject Purchase Request Wizard'

    request_id = fields.Many2one('purchase.request', required=True)
    reason = fields.Text(string="Rejection Reason", required=True)

    def action_confirm(self):
        self.ensure_one()
        if not self.reason:
            raise UserError(_("Please provide a rejection reason."))
        req = self.request_id
        req.rejection_reason = self.reason
        req.state = 'rejected'
        req.message_post(body=_("Purchase Request %s rejected by %s. Reason: %s") % (req.name, self.env.user.name, self.reason))
        return {'type': 'ir.actions.act_window_close'}

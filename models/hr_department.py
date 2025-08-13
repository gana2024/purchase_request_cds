# -*- coding: utf-8 -*-

##############################################################################
#    Copyright (c) 2021 CDS Solutions SRL. (http://cdsegypt.com)
#    Maintainer: Eng.Ramadan Khalil (<ramadan.khalil@cdsegypt.com>)
#    It is forbidden to publish, distribute, sublicense, or sell copies
#    of the Software or modified copies of the Software.
##############################################################################

from odoo import api, fields, models
from datetime import date

class HrDepartment(models.Model):
    _inherit = 'hr.department'

    budget_limit = fields.Float(string="Budget Limit", default=100000)
    purchase_request_ids = fields.One2many(
        'purchase.request', 'department_id', string="Purchase Requests"
    )
    current_month_spent = fields.Float(string="Current Month Spent", compute='_compute_budget_spent', store=True)
    remaining_budget = fields.Float(string="Remaining Budget", compute='_compute_budget_spent', store=True)

    @api.depends('purchase_request_ids.total_amount', 'purchase_request_ids.state', 'purchase_request_ids.request_date')
    def _compute_budget_spent(self):
        today = date.today()
        month_start = today.replace(day=1)
        for dept in self:
            requests = dept.purchase_request_ids.filtered(lambda r: r.request_date and r.request_date >= month_start and r.state in ('purchase_approved', 'converted'))
            spent = sum(requests.mapped('total_amount'))
            dept.current_month_spent = spent
            dept.remaining_budget = max(dept.budget_limit - spent, 0.0)

    def action_department_purchase_requests(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Purchase Requests',
            'res_model': 'purchase.request',
            'view_mode': 'tree,form',
            'target': 'current',
            'domain': [('department_id', '=', self.id)],
        }

    def action_department_own_purchase_requests(self):
        return {
            'type': 'ir.actions.act_window',
            'name': 'Own Purchase Requests',
            'res_model': 'purchase.request',
            'view_mode': 'tree,form',
            'target': 'current',
            'domain': [('department_id', '=', self.id), ('requested_by', '=', self.env.user.id)],
        }

    def action_department_budget_analysis(self):
        # تقدر تحط أي منطق هنا
        return {
            'type': 'ir.actions.act_window',
            'name': 'Budget Analysis',
            'res_model': 'department.budget',
            'view_mode': 'tree,form',
            'target': 'current',
            'domain': [('department_id', '=', self.id)],
        }

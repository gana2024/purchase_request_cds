# -*- coding: utf-8 -*-

##############################################################################
#    Copyright (c) 2021 CDS Solutions SRL. (http://cdsegypt.com)
#    Maintainer: Eng.Ramadan Khalil (<ramadan.khalil@cdsegypt.com>)
#    It is forbidden to publish, distribute, sublicense, or sell copies
#    of the Software or modified copies of the Software.
##############################################################################


from odoo import api, fields, models, _
from odoo.exceptions import ValidationError, UserError
from datetime import datetime, date


class PurchaseRequest(models.Model):
    _name = 'purchase.request'
    _description = 'Purchase Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string="Request Number", required=True, copy=False, readonly=True, default='New')
    request_date = fields.Date(string="Request Date", default=fields.Date.context_today, tracking=True)
    requested_by = fields.Many2one('res.users', string="Requester", default=lambda self: self.env.user, tracking=True)
    department_id = fields.Many2one('hr.department', string='Department', required=True,
                                    default=lambda self: self.env.user.employee_id.department_id)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('dept_approved', 'Department Approved'),
        ('purchase_approved', 'Purchase Approved'),
        ('rejected', 'Rejected'),
        ('converted', 'Converted to PO'),

    ], string="Status", default='draft', tracking=True)

    total_amount = fields.Monetary(string="Total Amount", compute='_compute_total_amount', store=True)
    currency_id = fields.Many2one('res.currency', default=lambda self: self.env.company.currency_id)
    budget_limit = fields.Float(related='department_id.budget_limit', string="Department Budget", readonly=True)

    line_ids = fields.One2many('purchase.request.line', 'request_id', string="Request Lines", required=True)
    justification = fields.Text(string="Justification" ,readonly=True)
    rejection_reason = fields.Text(string="Rejection Reason", readonly=True)
    purchase_order_id = fields.Many2one('purchase.order', string='Purchase Order', readonly=True)

    priority = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('urgent', 'Urgent')
    ], string="Priority", default='medium', tracking=True)




    requires_budget_check = fields.Boolean(string="Requires Budget Check", compute="_compute_requires_budget_check", store=True)

    def action_view_purchase_order(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Purchase Order'),
            'res_model': 'purchase.order',
            'view_mode': 'form',
            'res_id': self.purchase_order_id.id,
        }

    @api.depends('total_amount', 'budget_limit')
    def _compute_requires_budget_check(self):
        for rec in self:
            rec.requires_budget_check = rec.total_amount > rec.budget_limit

    def _check_budget_before_progress(self):
        for rec in self:
            dept = rec.department_id
            remaining = getattr(dept, 'remaining_budget', False)
            if remaining is False:
                remaining = dept.budget_limit
            if remaining and rec.total_amount > remaining:
                raise UserError(_("This request exceeds the department remaining budget. Please review or adjust the request."))

    @api.model
    def create(self, vals):
        if vals.get('name', 'New') == 'New':
            vals['name'] = self.env['ir.sequence'].next_by_code('purchase.request') or 'New'
        return super().create(vals)

    @api.depends('line_ids.line_total')
    def _compute_total_amount(self):
        for rec in self:
            rec.total_amount = sum(line.line_total for line in rec.line_ids)

    @api.constrains('total_amount', 'justification', 'state')
    def _check_justification(self):
        for rec in self:
            if rec.state in ['submitted', 'dept_approved', 'purchase_approved'] and rec.total_amount > 5000 and not rec.justification:
                raise ValidationError(_("Justification is required for requests over $5,000."))

    def action_submit(self):
        for rec in self:
            if not rec.line_ids:
                raise UserError(_("Please add at least one product line before submitting."))
            if not rec.department_id:
                raise UserError(_("Please specify your department before submitting."))
            if not rec.priority:
                raise UserError(_("Please set a priority for the request."))

            for line in rec.line_ids:
                if not line.product_id:
                    raise UserError(_("Product is required on all lines."))

            rec._check_budget_before_progress()

            if rec.department_id.manager_id and rec.department_id.manager_id.user_id:
                rec.activity_schedule(
                    'mail.mail_activity_data_todo',
                    user_id=rec.department_id.manager_id.user_id.id,
                    note=_("You have a new Purchase Request (%s) to review.") % rec.name
                )
            if rec.total_amount > 5000 and not rec.justification:
                return {
                    'name': _('Justification Required'),
                    'type': 'ir.actions.act_window',
                    'res_model': 'purchase.request.justification.wizard',
                    'view_mode': 'form',
                    'target': 'new',
                    'context': {
                        'default_request_id': rec.id
                    }
                }

            rec.state = 'submitted'
            rec.message_post(body=_("Purchase Request %s submitted by %s.") % (rec.name, self.env.user.name))

    def action_dept_approve(self):
        for rec in self:
            if rec.state != 'submitted':
                raise UserError(_("Only submitted requests can be department approved."))
            manager_user = rec.department_id.manager_id and rec.department_id.manager_id.user_id
            if not manager_user or self.env.user != manager_user:
                raise UserError(_("Only the department manager of this request can approve it."))
            rec.state = 'dept_approved'
            try:
                group_purchase_manager = self.env.ref('purchase_request.group_purchase_manager')
                for user in group_purchase_manager.users:
                    rec.activity_schedule(
                        'mail.mail_activity_data_todo',
                        user_id=user.id,
                        note=_("Purchase Request %s is department-approved and needs your review.") % rec.name
                    )
            except ValueError:
                pass

    def action_purchase_approve(self):
        for rec in self:
            if rec.state != 'dept_approved':
                raise UserError(_("Only department-approved requests can be purchase-approved."))
            if not self.env.user.has_group('purchase_request.group_purchase_manager'):
                raise UserError(_("Only Purchase Managers can approve at this stage."))
            # Budget check again at this stage
            rec._check_budget_before_progress()
            rec.state = 'purchase_approved'
            rec.message_post(body=_("Purchase Request %s approved by Purchase Manager %s.") % (rec.name, self.env.user.name))

    def action_reject(self):
        for rec in self:
            if rec.state not in ('submitted', 'dept_approved'):
                raise UserError(_("Only submitted or department-approved requests can be rejected."))
            manager_user = rec.department_id.manager_id and rec.department_id.manager_id.user_id
            is_dept_manager = manager_user and (self.env.user == manager_user)
            is_purchase_manager = self.env.user.has_group('purchase_request.group_purchase_manager')
            if not (is_dept_manager or is_purchase_manager):
                raise UserError(_("You do not have rights to reject this request."))
            if not rec.rejection_reason:
                return {
                    'name': _('Rejection Reason'),
                    'type': 'ir.actions.act_window',
                    'res_model': 'purchase.request.reject.wizard',
                    'view_mode': 'form',
                    'target': 'new',
                    'context': {'default_request_id': rec.id},
                }
            rec.state = 'rejected'
            rec.message_post(body=_("Purchase Request %s rejected by %s. Reason: %s") % (rec.name, self.env.user.name, rec.rejection_reason))

    def action_set_draft(self):
        for rec in self:
            rec.state = 'draft'
            rec.message_post(body=_("Purchase Request %s reset to draft by %s.") % (rec.name, self.env.user.name))

    def action_create_po(self):
        PurchaseOrder = self.env['purchase.order']
        for rec in self:
            if rec.state != 'purchase_approved':
                raise UserError(_("Purchase Orders can only be created after purchase approval."))
            if not self.env.user.has_group('purchase_request.group_purchase_manager'):
                raise UserError(_("Only Purchase Managers can create Purchase Orders."))

            po_lines_by_vendor = {}
            for line in rec.line_ids:
                vendor_partner = line.supplier_id or \
                                 (line.product_id.product_tmpl_id.preferred_supplier_ids[:1] and
                                  line.product_id.product_tmpl_id.preferred_supplier_ids[:1][0]) or \
                                 (line.product_id.seller_ids[:1] and line.product_id.seller_ids[:1][0].name)

                if not vendor_partner:
                    raise UserError(_("No supplier found for product %s.") % line.product_id.display_name)

                po_lines_by_vendor.setdefault(vendor_partner.id, []).append(line)

            created_po = False

            for vendor_id, lines in po_lines_by_vendor.items():
                po_vals = {
                    'partner_id': vendor_id,
                    'origin': rec.name,
                    'order_line': [
                        (0, 0, {
                            'product_id': l.product_id.id,
                            'name': l.product_id.display_name,
                            'product_qty': l.quantity,
                            'product_uom': l.uom_id.id,
                            'price_unit': l.estimated_price,
                            'date_planned': fields.Date.today(),
                        }) for l in lines
                    ]
                }
                po = PurchaseOrder.create(po_vals)

                if not created_po:
                    created_po = po
                    rec.purchase_order_id = po.id
                for pol in po.order_line:
                    tmpl = pol.product_id.product_tmpl_id
                    try:
                        tmpl.last_purchase_price = pol.price_unit
                    except Exception:
                        pass

            if created_po:
                rec.state = 'converted'
                rec.message_post(body=_("Purchase Orders have been created for request %s.") % rec.name)


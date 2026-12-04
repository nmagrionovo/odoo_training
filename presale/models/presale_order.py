from odoo import Command, _, api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools import email_normalize


class PresaleOrder(models.Model):
    _name = 'presale.order'
    _description = 'Presale Order'
    _order = 'id desc'
    _check_company_auto = True

    name = fields.Char(string='Number', required=True, readonly=True, copy=False, default=lambda self: _('New'))
    partner_id = fields.Many2one('res.partner', string='Customer', required=True, check_company=True)
    company_id = fields.Many2one('res.company', required=True, default=lambda self: self.env.company)
    state = fields.Selection(
        [('draft', 'Draft'), ('confirmed', 'Confirmed')],
        required=True, default='draft', readonly=True, copy=False,
    )
    active = fields.Boolean(default=True, copy=False)
    line_ids = fields.One2many('presale.order.line', 'presale_id', string='Lines', copy=True)

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access('create')
        sequence = self.env.ref('presale.seq_presale_order')
        return super().create([
            dict(vals, name=sequence.next_by_id(), state='draft') for vals in vals_list
        ])

    def write(self, vals):
        if {'name', 'state'} & vals.keys():
            raise UserError(_('The number and status are managed by the presale workflow.'))
        return super().write(vals)

    def action_validate(self):
        self.ensure_one()
        if not self.env.user.has_group('presale.group_presale_user'):
            raise AccessError(_('Only Presale users can validate presales.'))
        self.check_access('write')

        # Serialize the transition before creating any Sales or mail records.
        self.lock_for_update(allow_referencing=True)
        if self.state == 'confirmed':
            return True
        if not self.active:
            raise UserError(_('Restore the presale before validating it.'))
        if not self.line_ids:
            raise UserError(_('Add at least one line before validating the presale.'))

        recipient = email_normalize(self.create_uid.email or '')
        if not recipient:
            raise UserError(_('The presale creator must have a valid email address before validation.'))

        self.env['sale.order'].with_company(self.company_id).create({
            'presale_id': self.id,
            'company_id': self.company_id.id,
            'partner_id': self.partner_id.id,
            'user_id': self.env.uid,
            'state': 'draft',
            'order_line': [Command.create({
                'product_id': line.product_id.id,
                'product_uom_id': line.product_id.uom_id.id,
                'product_uom_qty': line.quantity,
                'price_unit': line.price_unit,
            }) for line in self.line_ids],
        })
        super().write({'state': 'confirmed'})
        self.env.ref('presale.mail_template_presale_validated').send_mail(
            self.id, force_send=False, email_values={
                'email_to': recipient,
                'email_cc': False,
                'recipient_ids': [Command.clear()],
            },
        )
        return True

    @api.model
    def _cron_archive_confirmed(self):
        self.search([('active', '=', True), ('state', '=', 'confirmed')]).action_archive()


class PresaleOrderLine(models.Model):
    _name = 'presale.order.line'
    _description = 'Presale Order Line'
    _check_company_auto = True

    presale_id = fields.Many2one('presale.order', required=True, ondelete='cascade', index=True)
    company_id = fields.Many2one(related='presale_id.company_id', store=True, index=True)
    product_id = fields.Many2one(
        'product.product', required=True, domain=[('sale_ok', '=', True)], check_company=True,
    )
    quantity = fields.Float(required=True, default=1.0, digits='Product Unit')
    price_unit = fields.Float(string='Unit Price', required=True, min_display_digits='Product Price')

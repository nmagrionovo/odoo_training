from odoo import fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    presale_id = fields.Many2one(
        'presale.order', string='Presale', readonly=True, copy=False,
        ondelete='restrict', check_company=True, groups='presale.group_presale_user',
    )

    _unique_presale = models.Constraint(
        'UNIQUE(presale_id)', 'A presale can only be linked to one sales order.',
    )

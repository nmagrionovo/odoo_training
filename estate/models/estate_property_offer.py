from odoo import fields, models

class Estate0ffer(models.Model):
    _name = "estate.property.offer"
    _description = "Offers made for real estates"

    price = fields. Float()
    status = fields.Selection(
        [
            ("accepted", "Accepted"),
            ("refused", "Refused"),
        ],
        copy=False,
    )

    partner_id = fields.Many2one("res.partner", required=True)
    property_id = fields.Many2one("estate.property", required=True)
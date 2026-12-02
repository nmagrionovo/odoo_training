from odoo import fields, models, api
from datetime import timedelta
from odoo.exceptions import UserError, ValidationError
from odoo.tools.translate import _

class Estate0ffer(models.Model):
    _name = "estate.property.offer"
    _description = "Offers made for real estates"
    _order = "price desc"

    _check_price = models.Constraint("CHECK (price > 0)", "The offer price must be greater than zero")

    price = fields.Float()
    status = fields.Selection(
        [
            ("accepted", "Accepted"),
            ("refused", "Refused"),
        ],
        copy=False,
    )


    partner_id = fields.Many2one("res.partner", required=True)
    property_id = fields.Many2one("estate.property", required=True)

    property_type_id = fields.Many2one(related="property_id.property_type_id", store=True)
    validity = fields.Integer(default=7)

    date_deadline = fields.Date(
        string="Date of Deadline",
        compute="_compute_date_deadline",
        inverse="_inverse_date_deadline",
    )

    @api.depends("create_date", "validity")
    def _compute_date_deadline(self):
        for offer in self:
            creation_date = fields.Date.to_date(offer.create_date) or fields.Date.today()
            offer.date_deadline = creation_date + timedelta(days=offer.validity)

    def _inverse_date_deadline(self):
        for offer in self:
            if offer.date_deadline:
                creation_date = fields.Date.to_date(offer.create_date) or fields.Date.today()
                offer.validity = (offer.date_deadline - creation_date).days

    def action_accept(self):
        self.ensure_one()
        if "accepted" in self.property_id.offer_ids.mapped("status"):
            raise UserError(_("Text error"))
        self.status = "accepted"
        self.property_id.selling_price = self.price
        self.property_id.buyer_id = self.partner_id


    def action_refuse(self):
        self.ensure_one()
        self.status = "refused"
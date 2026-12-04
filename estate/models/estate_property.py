from odoo import fields, models, api
from dateutil.relativedelta import relativedelta
from odoo import api, fields, models
from odoo.tools.translate import _
from odoo.exceptions import UserError, ValidationError


class EstateProperty(models.Model):
    _name = 'estate.property'
    _description = 'Estate Property'
    _order = "id desc"

    visible = fields.Boolean(default=True)
    name = fields.Char(required=True)
    description = fields.Text(string='Description')

    _check_expected_price = models.Constraint(
        "CHECK (expected_price > 0)",
        "The expected price must be greater than zero.",
    )

    _check_selling_price = models.Constraint(
        "CHECK (selling_price >= 0)",
        "The selling price cannot be negative.",
    )

    state = fields.Selection(
        [
            ("new", "New"),
            ("received", "Received"),
            ("accepted", "Accepted"),
            ("sold", "Sold"),
            ("canceled", "Canceled"),
        ],
        required = True,
        copy = False,   #Indica che in caso di duplicazione del record questa proprietà non viene riportata
        default = "new"
    )

    def _default_date_availability(self):
        return fields.Date.today() + relativedelta(months=3)

    postcode = fields.Char(string='Postcode')
    date_availability = fields.Date(string='Date Availability', default = _default_date_availability, copy=False)
    expected_price = fields.Float(string='Expected Price', required=True)
    selling_price = fields.Float(string='Selling Price', readonly=True, copy=False)
    bedrooms = fields.Integer(string='Bedrooms', default=2)
    living_area = fields.Integer(string='Living Area')
    facades = fields.Integer(string='Facades')
    garage = fields.Boolean(string='Garage')
    garden = fields.Boolean(string='Garden')
    garden_area = fields.Integer(string='Garden Area')
    garden_orientation = fields.Selection(string='Garden Orientation', selection=[('north', 'North'), ('south', 'South'), ('east', 'East'), ('west', 'West')], help='Garden orientation')


    property_type_id = fields.Many2one("estate.property.type")

    buyer_id = fields.Many2one('res.partner', "Compratore")
    salesperson_id = fields.Many2one('res.users')

    offer_ids = fields.One2many('estate.property.offer', 'property_id')

    tag_ids = fields.Many2many('estate.property.tag')


    total_area = fields.Float(string='Area totale', compute="_compute_total_area")

    best_price = fields.Float(string="Best Price", compute="_compute_best_price")

    def action_sold(self):
        self.ensure_one()
        if self.state == "canceled":
            raise UserError(_("A canceled property cannot be sold."))
        self.state = "sold"

    def action_cancel(self):
        self.ensure_one()
        if self.state == "sold":
            raise UserError(_("A sold property cannot be canceled."))
        self.state = "canceled"

    @api.depends("living_area", "garden_area")
    def _compute_total_area(self):
        for rec in self:
            rec.total_area = rec.living_area + rec.garden_area

    @api.depends("offer_ids.price")
    def _compute_best_price(self):
        for rec in self:
            prices = rec.offer_ids.mapped("price")
            rec.best_price = max(prices, default=0.0)

    @api.onchange("garden")
    def _onchange_garden(self):
        for rec in self:
            if not rec.garden:
                rec.garden_area = 0
                rec.garden_orientation = False

    @api.onchange("date_availability")
    def _onchange_date_availability(self):
        today = fields.Date.context_today(self)
        if self.date_availability and self.date_availability < today:
            return {
                "warning": {
                    "title": _("Warning"),
                    "message": _("The availability date is in the past."),
                }
            }
    
    def unlink(self):
        for property_record in self:
            if property_record.state not in ('new', 'canceled'):
                raise UserError(_("Only new or canceled properties can be deleted."))

        return super().unlink()
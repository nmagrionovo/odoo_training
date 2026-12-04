from odoo import api, fields, models

class EstatePropertyType(models.Model):
    _name = 'estate.property.type'
    _description = 'Estate Property Type'
    _order = "sequence desc"

    _unique_name = models.Constraint(
        "UNIQUE(name)",
        "The property type name must be unique.",
    )

    name = fields.Char(string='Name')
    property_ids = fields.One2many('estate.property', "property_type_id")
    offer_ids = fields.One2many("estate.property.offer", "property_type_id")
    offer_count = fields.Integer(compute="_compute_offer_count")

    sequence = fields.Integer(default=1)

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            self.env["estate.property.tag"].create(
                {
                    "name": vals.get("name"),
                }
            )

        return super().create(vals_list)

    def unlink(self):
        self.property_ids.state = "canceled"
        return super().unlink()

    @api.depends("offer_ids")
    def _compute_offer_count(self):
        for property_type in self:
            property_type.offer_count = len(property_type.offer_ids)


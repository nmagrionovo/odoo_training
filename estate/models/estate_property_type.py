from odoo import fields, models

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

    sequence = fields.Integer(default=1)


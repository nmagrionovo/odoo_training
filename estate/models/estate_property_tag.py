from odoo import fields, models

class EstatePropertyTag(models.Model):
    _name = 'estate.property.tag'
    _description = 'Estate Property Tag'
    _unique_name = models.Constraint("UNIQUE(name)", "Tag name should be unique")
    _order = "name"

    name = fields.Char(required=True)
    color = fields.Integer()
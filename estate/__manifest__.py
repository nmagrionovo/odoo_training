{
    "name": "Real estate",
    "summary": "Test module",
    "version": "19.0.0.0",
    "license": "OEEL-1",
    "author": "",
    "depends": [
        "crm",
    ],
    "data": [
        "security/res_groups.xml",
        "security/ir.model.access.csv",
        # VIEWS
        "views/estate_property_views.xml",
        "views/estate_property_offers_views.xml",
        "views/estate_property_type_views.xml",
        "views/estate_property_tag_views.xml",
        "views/res_users_views.xml",
        "views/estate_menus.xml"
    ],
    "demo": [
        "demo/demo.xml",
    ]
}
from datetime import datetime

import pytz
from lxml import etree

from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import Form, TransactionCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestPresale(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        presale_group = 'presale.group_presale_user'
        sales_group = 'sales_team.group_sale_salesman'
        context = {'no_reset_password': True}
        cls.creator = new_test_user(
            cls.env, login='presale.creator', groups=presale_group,
            context=context, email='creator@example.invalid',
        )
        cls.validator = new_test_user(
            cls.env, login='presale.validator', groups=f'{presale_group},{sales_group}',
            context=context, email='validator@example.invalid',
        )
        cls.salesperson = new_test_user(
            cls.env, login='presale.salesperson', groups=sales_group,
            context=context, email='salesperson@example.invalid',
        )
        cls.customer = cls.env['res.partner'].create({
            'name': 'Presale Customer', 'email': 'customer@example.invalid',
        })
        cls.product = cls.env['product.product'].create({
            'name': 'Presale Product', 'list_price': 200.0, 'sale_ok': True,
        })
        cls.presale = cls.env['presale.order'].with_user(cls.creator)
        cls.sale = cls.env['sale.order']
        cls.mail = cls.env['mail.mail']

    def _create_presale(self, *, with_lines=True):
        vals = {'partner_id': self.customer.id}
        if with_lines:
            vals['line_ids'] = [Command.create({
                'product_id': self.product.id, 'quantity': 2.5, 'price_unit': 37.25,
            }), Command.create({
                'product_id': self.product.id, 'quantity': 1.0, 'price_unit': 0.0,
            })]
        return self.presale.create(vals)

    def _order_for(self, presale):
        return self.sale.search([('presale_id', '=', presale.id)])

    def _mail_for(self, presale):
        return self.mail.search([('model', '=', presale._name), ('res_id', '=', presale.id)])

    def test_sequence_and_list(self):
        first, second = self._create_presale(), self._create_presale()
        self.assertRegex(first.name, r'^PS\d{3,}$')
        self.assertEqual(int(second.name[2:]), int(first.name[2:]) + 1)
        arch = first.get_view(view_id=self.env.ref('presale.presale_order_view_list').id,
                              view_type='list')['arch']
        self.assertEqual(etree.fromstring(arch).xpath('/list/field/@name'), ['name', 'partner_id'])

    def test_create_presale_from_form(self):
        form = Form(self.presale, view='presale.presale_order_view_form')
        self.assertEqual(form.state, 'draft')
        form.partner_id = self.customer
        with form.line_ids.new() as line:
            line.product_id = self.product
            line.quantity = 3.0
            line.price_unit = 42.5
        presale = form.save()
        self.assertEqual(presale.partner_id, self.customer)
        self.assertEqual(presale.line_ids.product_id, self.product)
        self.assertEqual(presale.line_ids.quantity, 3.0)
        self.assertEqual(presale.line_ids.price_unit, 42.5)

    def test_validate_rejects_empty_presale(self):
        presale = self._create_presale(with_lines=False)
        with self.assertRaises(UserError):
            presale.with_user(self.validator).action_validate()
        self.assertEqual(presale.state, 'draft')
        self.assertFalse(self._order_for(presale))

    def test_presale_and_sales_permissions(self):
        presale = self._create_presale()
        menu = self.env.ref('presale.presale_order_menu')
        menus = self.env['ir.ui.menu']
        self.assertIn(menu.id, menus.with_user(self.creator)._visible_menu_ids())
        self.assertNotIn(menu.id, menus.with_user(self.salesperson)._visible_menu_ids())
        with self.assertRaises(AccessError):
            presale.with_user(self.salesperson).read(['name'])
        with self.assertRaises(AccessError):
            presale.line_ids.with_user(self.salesperson).read(['quantity'])
        with self.assertRaises(AccessError):
            presale.with_user(self.salesperson).action_validate()
        with self.assertRaises(AccessError):
            presale.action_validate()
        self.assertEqual(presale.state, 'draft')
        self.assertFalse(self._order_for(presale))
        self.assertFalse(self._mail_for(presale))

    def test_validate_copies_order_and_queues_one_mail_for_creator(self):
        presale = self._create_presale()
        for _attempt in range(2):
            presale.with_user(self.validator).action_validate()
        order = self._order_for(presale)
        self.assertEqual(len(order), 1)
        self.assertEqual(order.state, 'draft')
        self.assertEqual(order.partner_id, self.customer)
        self.assertEqual(order.user_id, self.validator)
        self.assertEqual(order.order_line.mapped('product_id'), self.product)
        self.assertEqual(order.order_line.mapped('product_uom_qty'), [2.5, 1.0])
        self.assertEqual(order.order_line.mapped('price_unit'), [37.25, 0.0])
        self.assertEqual(presale.state, 'confirmed')
        mail = self._mail_for(presale)
        self.assertEqual(len(mail), 1)
        self.assertEqual(mail.state, 'outgoing')
        self.assertEqual(mail.email_to, 'creator@example.invalid')
        self.assertFalse(mail.email_cc)
        self.assertFalse(mail.recipient_ids)
        self.assertEqual(mail.subject, presale.name)
        self.assertEqual(etree.HTML(mail.body_html).xpath('string(//body)').strip(),
                         f'Your presale order {presale.name} has been validated')

    def test_missing_creator_email(self):
        self.creator.email = False
        presale = self._create_presale()
        with self.assertRaisesRegex(UserError, 'creator.*email'):
            presale.with_user(self.validator).action_validate()
        self.assertEqual(presale.state, 'draft')
        self.assertFalse(self._order_for(presale))
        self.assertFalse(self._mail_for(presale))

    def test_archive_only_confirmed(self):
        draft, confirmed = self._create_presale(), self._create_presale()
        confirmed.with_user(self.validator).action_validate()
        order = self._order_for(confirmed)
        self.env['presale.order']._cron_archive_confirmed()
        self.env['presale.order']._cron_archive_confirmed()
        self.assertTrue(draft.active)
        self.assertTrue(confirmed.exists())
        self.assertFalse(confirmed.active)
        self.assertEqual(confirmed.state, 'confirmed')
        self.assertEqual(order.presale_id, confirmed)
        self.assertEqual(order.state, 'draft')

    def test_sale_form_send_buttons(self):
        view = self.env.ref('sale.view_order_form')
        for user, has_presale_group in [(self.validator, True), (self.salesperson, False)]:
            order = self.sale.with_user(user)
            arch = etree.fromstring(order.get_view(view_id=view.id, view_type='form')['arch'])
            for button_id, expression in [
                ('quotation_send_primary', "state != 'draft'"),
                ('quotation_send', "state not in ('sent', 'sale')"),
            ]:
                buttons = arch.xpath(f"//header/button[@id='{button_id}']")
                self.assertEqual(len(buttons), int(has_presale_group))
                if has_presale_group:
                    self.assertEqual(buttons[0].get('invisible'), expression)
        arch = view.get_combined_arch()
        elements = etree.fromstring(arch)
        reference, next_label = elements.xpath(
            "//group[@name='order_details']/field[@name='presale_id']"
            " | //group[@name='order_details']/field[@name='presale_id']/following-sibling::*[1]"
        )
        self.assertEqual(reference.tag, 'field')
        self.assertTrue(next_label.xpath("label[@for='date_order']"))
        for button_id in ['send_proforma_primary', 'send_proforma']:
            button, = elements.xpath(f"//header/button[@id='{button_id}']")
            self.assertEqual(button.get('groups'), 'sale.group_proforma_sales')

    def test_archive_schedule_is_midnight_utc(self):
        cron = self.env.ref('presale.ir_cron_archive_presale_orders')
        self.assertEqual((cron.interval_number, cron.interval_type), (1, 'days'))
        self.assertEqual(cron.with_user(cron.user_id).env.tz, pytz.UTC)
        self.assertEqual(cron.nextcall.time(), datetime.min.time())

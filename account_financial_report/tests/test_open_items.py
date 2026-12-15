# Author: Julien Coux
# Copyright 2016 Camptocamp SA
# Copyright 2024 Tecnativa - Carolina Fernandez
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from datetime import timedelta

from odoo import Command
from odoo.fields import Date
from odoo.tests import Form, tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon


@tagged("post_install", "-at_install")
class TestOpenItems(AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.env = cls.env(
            context=dict(
                cls.env.context,
                mail_create_nolog=True,
                mail_create_nosubscribe=True,
                mail_notrack=True,
                no_reset_password=True,
                tracking_disable=True,
            )
        )
        cls.account001 = cls.env["account.account"].create(
            {
                "code": "001",
                "name": "Account 001",
                "account_type": "income_other",
                "reconcile": True,
            }
        )

    def test_partner_filter(self):
        partner_1 = self.env.ref("base.res_partner_1")
        partner_2 = self.env.ref("base.res_partner_2")
        partner_3 = self.env.ref("base.res_partner_3")
        partner_4 = self.env.ref("base.res_partner_4")
        partner_1.write({"is_company": False, "parent_id": partner_2.id})
        partner_3.write({"is_company": False})

        expected_list = [partner_2.id, partner_3.id, partner_4.id]
        context = {
            "active_ids": [partner_1.id, partner_2.id, partner_3.id, partner_4.id],
            "active_model": "res.partner",
        }

        wizard = self.env["open.items.report.wizard"].with_context(**context)
        self.assertEqual(wizard._default_partners(), expected_list)

    def test_open_items_grouped_by(self):
        open_item_wizard = self.env["open.items.report.wizard"]
        all_accounts = self.env["account.account"].search(
            [
                ("reconcile", "=", True),
            ],
            order="code",
        )
        wizard = open_item_wizard.create(
            {
                "date_at": Date.today(),
                "account_code_from": self.account001.id,
                "account_code_to": all_accounts[-1].id,
                "grouped_by": "salesperson",
            }
        )
        wizard.on_change_account_range()
        res = wizard._prepare_report_data()
        self.assertEqual(res["grouped_by"], wizard.grouped_by)

    def _create_posted_move(
        self, journal, move_date, partner, debit_acc, credit_acc, amount
    ):
        move = self.env["account.move"].create(
            {
                "journal_id": journal.id,
                "date": move_date,
                "line_ids": [
                    Command.create(
                        {
                            "account_id": debit_acc.id,
                            "partner_id": partner.id,
                            "debit": amount,
                            "credit": 0.0,
                        }
                    ),
                    Command.create(
                        {
                            "account_id": credit_acc.id,
                            "partner_id": partner.id,
                            "debit": 0.0,
                            "credit": amount,
                        }
                    ),
                ],
            }
        )
        move.action_post()
        return move

    def test_empty_account_ids_includes_all_reconcilable_accounts(self):
        today = Date.today()
        cutoff = today - timedelta(days=1)
        company = self.company_data["company"]
        receivable = self.company_data["default_account_receivable"]
        payable = self.company_data["default_account_payable"]
        revenue = self.company_data["default_account_revenue"]
        expense = self.company_data["default_account_expense"]
        misc_journal = self.company_data["default_journal_misc"]
        partner = self.env["res.partner"].create({"name": "Optional Filter Partner"})

        move_1 = self._create_posted_move(
            misc_journal, today - timedelta(days=3), partner, receivable, revenue, 100.0
        )
        move_2 = self._create_posted_move(
            misc_journal, today, partner, revenue, receivable, 100.0
        )
        self._create_posted_move(
            misc_journal, today - timedelta(days=2), partner, expense, payable, 50.0
        )
        lines_to_reconcile = (move_1 | move_2).line_ids.filtered(
            lambda line: line.account_id == receivable
        )
        lines_to_reconcile.reconcile()

        for report_name in ("open_items", "aged_partner_balance"):
            wizard_model_name = report_name.replace("_", ".") + ".report.wizard"
            wizard_model = self.env[wizard_model_name]
            self.assertFalse(wizard_model._fields["account_ids"].required)
            with Form(wizard_model.with_company(company)) as wiz_form:
                wiz_form.date_at = cutoff
            wizard = wiz_form.save()
            self.assertEqual(wizard.company_id, company)
            self.assertFalse(wizard.account_ids)
            wizard.partner_ids = partner
            data = wizard._prepare_report_data()
            data["date_at"] = Date.to_string(wizard.date_at)
            report = self.env[f"report.account_financial_report.{report_name}"]
            values = report._get_report_values(wizard.ids, data)
            if report_name == "open_items":
                self.assertEqual(
                    set(values["accounts_data"]), {receivable.id, payable.id}
                )
                self.assertAlmostEqual(
                    values["total_amount"][receivable.id]["residual"], 100.0
                )
                self.assertAlmostEqual(
                    values["total_amount"][payable.id]["residual"], -50.0
                )
            else:
                residuals = {
                    acc["id"]: acc["residual"] for acc in values["aged_partner_balance"]
                }
                self.assertEqual(set(residuals), {receivable.id, payable.id})
                self.assertAlmostEqual(residuals[receivable.id], 100.0)
                self.assertAlmostEqual(residuals[payable.id], -50.0)

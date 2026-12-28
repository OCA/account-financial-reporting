# Copyright 2026 Acysos S.L.
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl-3.0).

from odoo.fields import Command
from odoo.tests.common import TransactionCase


class TestAccountEbitdaReport(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Ensure that models are loaded
        cls.report_bottom_up = cls.env.ref(
            "account_ebitda_report.mis_report_ebitda_bottom_up",
            raise_if_not_found=False,
        )
        cls.report_top_down = cls.env.ref(
            "account_ebitda_report.mis_report_ebitda_top_down", raise_if_not_found=False
        )
        cls.report_pro = cls.env.ref(
            "account_ebitda_report.mis_report_ebitda_pro", raise_if_not_found=False
        )

    def test_01_reports_loaded(self):
        """Test if the MIS reports are correctly loaded into the database."""
        self.assertTrue(self.report_bottom_up, "Bottom-up EBITDA report not loaded.")
        self.assertTrue(self.report_top_down, "Top-down EBITDA report not loaded.")
        self.assertTrue(self.report_pro, "Professional EBITDA report not loaded.")

    def test_02_kpi_expressions(self):
        """Test if the KPIs exist and have expressions defined."""
        if self.report_pro:
            kpi_revenue = self.env.ref("account_ebitda_report.mis_kpi_pro_revenue")
            self.assertTrue(kpi_revenue)
            self.assertTrue(kpi_revenue.expression)

            kpi_ebitda = self.env.ref("account_ebitda_report.mis_kpi_pro_ebitda")
            self.assertTrue(kpi_ebitda)
            self.assertIn("REV", kpi_ebitda.expression)

    def test_03_account_tags(self):
        """Test if the required account tags are created."""
        tag = self.env.ref(
            "account_ebitda_report.account_tag_ebitda_taxes", raise_if_not_found=False
        )
        self.assertTrue(tag, "EBITDA / Taxes tag not loaded.")

        tag_ma = self.env.ref(
            "account_ebitda_report.account_tag_ebitda_ma_salary",
            raise_if_not_found=False,
        )
        self.assertTrue(tag_ma, "EBITDA / M&A Owner Salary tag not loaded.")

    def test_04_ebitda_other_expense(self):
        """Include other expenses before applying interest adjustments."""
        company = self.env["res.company"].create(
            {
                "name": "EBITDA Other Expense Test",
            }
        )
        env = self.env(
            context=dict(
                self.env.context,
                allowed_company_ids=[company.id],
            )
        )

        def create_account(code, name, account_type):
            return env["account.account"].create(
                {
                    "code": code,
                    "name": name,
                    "account_type": account_type,
                    "company_ids": [Command.set([company.id])],
                }
            )

        revenue = create_account("QA01", "Revenue", "income")
        opex = create_account("QA02", "Operating expenses", "expense")
        da = create_account("QA03", "Depreciation", "expense_depreciation")
        interest = create_account("QA04", "Interest", "expense_other")
        clearing = create_account("QA05", "Clearing", "asset_current")

        interest.tag_ids = [
            Command.link(env.ref("account_ebitda_report.account_tag_ebitda_int_exp").id)
        ]

        journal = env["account.journal"].create(
            {
                "name": "EBITDA Test",
                "code": "EBT",
                "type": "general",
                "company_id": company.id,
            }
        )

        def move_line(account, debit=0, credit=0):
            return Command.create(
                {
                    "name": account.name,
                    "account_id": account.id,
                    "debit": debit,
                    "credit": credit,
                }
            )

        move = env["account.move"].create(
            {
                "move_type": "entry",
                "journal_id": journal.id,
                "company_id": company.id,
                "date": "2026-12-15",
                "line_ids": [
                    move_line(revenue, credit=192000),
                    move_line(opex, debit=12000),
                    move_line(da, debit=96000),
                    move_line(interest, debit=208000),
                    move_line(clearing, credit=124000),
                ],
            }
        )
        move.action_post()

        for xmlid in (
            "mis_report_ebitda_bottom_up",
            "mis_report_ebitda_top_down",
            "mis_report_ebitda_pro",
        ):
            with self.subTest(report=xmlid):
                report = env.ref(f"account_ebitda_report.{xmlid}")
                result = report.evaluate(
                    report._prepare_aep(company),
                    date_from="2026-01-01",
                    date_to="2026-12-31",
                )
                self.assertAlmostEqual(result["EBITDA"], 180000.0)
                self.assertAlmostEqual(result["INT_EXP"], 208000.0)

                if xmlid == "mis_report_ebitda_bottom_up":
                    self.assertAlmostEqual(result["NET"], -124000.0)
                else:
                    self.assertAlmostEqual(result["OPEX"], 12000.0)

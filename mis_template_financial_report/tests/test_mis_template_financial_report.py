# Copyright 2020 Hunki Enterprises BV
# Copyright 2021 Opener B.V. <stefan@opener.am>
# License AGPL-3.0 or later (https://www.gnu.org/licenses/agpl).
from odoo import Command
from odoo.tests.common import TransactionCase


class TestMisTemplateFinancialReport(TransactionCase):
    def test_mis_template_financial_report(self):
        instance = self.env["mis.report.instance"].create(
            {
                "name": "Balance Sheet",
                "report_id": self.env.ref("mis_template_financial_report.report_bs").id,
            }
        )
        self.assertTrue(instance.allow_horizontal)
        instance.horizontal = True
        result_dict = instance.compute()
        self.assertEqual(len(result_dict.get("split_matrices", [])), 2)

    def test_balance_sheet_includes_year_to_date_profit(self):
        company = self.env["res.company"].create(
            {
                "name": "Balance Sheet Test Company",
                "fiscalyear_last_month": "6",
                "fiscalyear_last_day": 30,
            }
        )
        account_model = self.env["account.account"].with_company(company)
        asset, income, unallocated, equity = account_model.create(
            [
                {
                    "name": name,
                    "code": code,
                    "account_type": account_type,
                    "company_ids": [Command.link(company.id)],
                }
                for name, code, account_type in (
                    ("Test Asset", "190100", "asset_current"),
                    ("Test Income", "390100", "income"),
                    ("Test Unallocated Earnings", "290100", "equity_unaffected"),
                    ("Test Equity", "290200", "equity"),
                )
            ]
        )
        journal = (
            self.env["account.journal"]
            .with_company(company)
            .create(
                {
                    "name": "Balance Sheet Test Journal",
                    "code": "BST",
                    "type": "general",
                    "company_id": company.id,
                }
            )
        )
        move_model = self.env["account.move"].with_company(company)
        moves = move_model.create(
            [
                {
                    "journal_id": journal.id,
                    "date": date,
                    "line_ids": [
                        Command.create({"account_id": debit.id, "debit": amount}),
                        Command.create({"account_id": credit.id, "credit": amount}),
                    ],
                }
                for date, debit, credit, amount in (
                    ("2024-06-30", asset, income, 40),
                    ("2024-07-01", asset, income, 120),
                    ("2024-08-01", asset, income, 30),
                    ("2025-06-30", unallocated, equity, 25),
                )
            ]
        )
        moves.action_post()

        report = self.env.ref("mis_template_financial_report.report_bs")
        instance_model = self.env["mis.report.instance"].with_company(company)
        for period, date_from, date_to, profit, current_earnings in (
            ("August 2024", "2024-08-01", "2024-08-31", 30, 150),
            ("Fiscal year 2024/25", "2024-07-01", "2025-06-30", 150, 125),
        ):
            with self.subTest(period=period):
                instance = instance_model.create(
                    {
                        "name": period,
                        "report_id": report.id,
                        "company_id": company.id,
                        "date_from": date_from,
                        "date_to": date_to,
                        "period_ids": [Command.create({"name": period})],
                    }
                )
                amount_by_label = {
                    row["label"]: row["cells"][0]["val"]
                    for row in instance.compute()["body"]
                }
                expected_amounts = {
                    "assets": 190,
                    "liability_header": 190,
                    "pl": profit,
                    "current_ue": current_earnings,
                    "previous_ue": 40,
                }
                self.assertEqual(
                    {
                        kpi.name: amount_by_label[kpi.description]
                        for kpi in report.kpi_ids
                        if kpi.name in expected_amounts
                    },
                    expected_amounts,
                )

# Author: Julien Coux
# Copyright 2016 Camptocamp SA
# Copyright 2020 ForgeFlow S.L. (https://www.forgeflow.com)
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

import re

from odoo import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon

from .helpers import check_all_accounts_loaded


@tagged("post_install", "-at_install")
class TestTrialBalanceReport(AccountTestInvoicingCommon):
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
        # Remove previous account groups and related invoices to avoid conflicts
        group_obj = cls.env["account.group"]
        cls.group1 = group_obj.create({"code_prefix_start": "1", "name": "Group 1"})
        cls.group11 = group_obj.create(
            {"code_prefix_start": "11", "name": "Group 11", "parent_id": cls.group1.id}
        )
        cls.group2 = group_obj.create({"code_prefix_start": "2", "name": "Group 2"})
        # Set accounts
        cls.account001 = cls._create_account_account(
            cls,
            {
                "code": "001",
                "name": "Account 001",
                "account_type": "income_other",
            },
        )
        cls.account100 = cls.company_data["default_account_receivable"]
        cls.account110 = cls.env["account.account"].search(
            [
                (
                    "account_type",
                    "=",
                    "equity_unaffected",
                ),
            ],
            limit=1,
        )
        cls.account200 = cls._create_account_account(
            cls,
            {
                "code": "200",
                "name": "Account 200",
                "account_type": "income_other",
            },
        )
        cls.account300 = cls._create_account_account(
            cls,
            {
                "code": "300",
                "name": "Account 300",
                "account_type": "income_other",
            },
        )
        cls.account201 = cls._create_account_account(
            cls,
            {
                "code": "201",
                "name": "Account 201",
                "account_type": "income_other",
            },
        )
        cls.previous_fy_date_start = "2015-01-01"
        cls.previous_fy_date_end = "2015-12-31"
        cls.fy_date_start = "2016-01-01"
        cls.fy_date_end = "2016-12-31"
        cls.date_start = "2016-01-01"
        cls.date_end = "2016-12-31"
        cls.partner = cls.env.ref("base.res_partner_12")
        cls.unaffected_account = cls.env["account.account"].search(
            [
                (
                    "account_type",
                    "=",
                    "equity_unaffected",
                ),
            ],
            limit=1,
        )

    def _create_account_account(self, vals):
        item = self.env["account.account"].create(vals)
        return item

    def _add_move(
        self,
        date,
        receivable_debit,
        receivable_credit,
        income_debit,
        income_credit,
        unaffected_debit=0,
        unaffected_credit=0,
    ):
        journal = self.env["account.journal"].search(
            [("company_id", "=", self.env.user.company_id.id)], limit=1
        )
        partner = self.env.ref("base.res_partner_12")
        move_vals = {
            "journal_id": journal.id,
            "date": date,
            "line_ids": [
                (
                    0,
                    0,
                    {
                        "debit": receivable_debit,
                        "credit": receivable_credit,
                        "partner_id": partner.id,
                        "account_id": self.account100.id,
                    },
                ),
                (
                    0,
                    0,
                    {
                        "debit": income_debit,
                        "credit": income_credit,
                        "partner_id": partner.id,
                        "account_id": self.account200.id,
                    },
                ),
                (
                    0,
                    0,
                    {
                        "debit": unaffected_debit,
                        "credit": unaffected_credit,
                        "partner_id": partner.id,
                        "account_id": self.account110.id,
                    },
                ),
                (
                    0,
                    0,
                    {
                        "debit": receivable_debit,
                        "credit": receivable_credit,
                        "partner_id": partner.id,
                        "account_id": self.account300.id,
                    },
                ),
                (
                    0,
                    0,
                    {
                        "debit": receivable_credit,
                        "credit": receivable_debit,
                        "partner_id": partner.id,
                        "account_id": self.account201.id,
                    },
                ),
            ],
        }
        move = self.env["account.move"].create(move_vals)
        move.action_post()

    def _get_report_lines(
        self,
        with_partners=False,
        account_ids=False,
        show_hierarchy=False,
        hide_account_without_moves=False,
        grouped_by=False,
    ):
        company = self.env.user.company_id
        trial_balance = self.env["trial.balance.report.wizard"].create(
            {
                "date_from": self.date_start,
                "date_to": self.date_end,
                "target_move": "posted",
                "hide_account_at_0": True,
                "hide_account_without_moves": hide_account_without_moves,
                "show_hierarchy": show_hierarchy,
                "company_id": company.id,
                "account_ids": account_ids,
                "fy_start_date": self.fy_date_start,
                "show_partner_details": with_partners,
                "grouped_by": grouped_by,
            }
        )
        data = trial_balance._prepare_report_data()
        res_data = self.env[
            "report.account_financial_report.trial_balance"
        ]._get_report_values(trial_balance, data)
        return res_data

    def check_account_in_report(self, account_id, trial_balance):
        account_in_report = False
        for account in trial_balance:
            if account["id"] == account_id and account["type"] == "account_type":
                account_in_report = True
                break
        return account_in_report

    def _get_account_lines(self, account_id, trial_balance):
        lines = False
        for account in trial_balance:
            if account["id"] == account_id and account["type"] == "account_type":
                lines = {
                    "initial_balance": account["initial_balance"],
                    "debit": account["debit"],
                    "credit": account["credit"],
                    "final_balance": account["ending_balance"],
                }
        return lines

    def _get_group_lines(self, group_id, trial_balance):
        lines = False
        for group in trial_balance:
            if group["id"] == group_id and group["type"] == "group_type":
                lines = {
                    "initial_balance": group["initial_balance"],
                    "debit": group["debit"],
                    "credit": group["credit"],
                    "final_balance": group["ending_balance"],
                }
        return lines

    def check_partner_in_report(self, account_id, partner_id, total_amount):
        partner_in_report = False
        if account_id in total_amount.keys():
            if partner_id in total_amount[account_id]:
                partner_in_report = True
        return partner_in_report

    def _get_partner_lines(self, account_id, partner_id, total_amount):
        acc_id = account_id
        prt_id = partner_id
        lines = {
            "initial_balance": total_amount[acc_id][prt_id]["initial_balance"],
            "debit": total_amount[acc_id][prt_id]["debit"],
            "credit": total_amount[acc_id][prt_id]["credit"],
            "final_balance": total_amount[acc_id][prt_id]["ending_balance"],
        }
        return lines

    def _sum_all_accounts(self, trial_balance, feature):
        total = 0.0
        for account in trial_balance:
            if account["type"] == "account_type":
                for key in account.keys():
                    if key == feature:
                        total += account[key]
        return total

    def test_00_account_group(self):
        self.assertTrue(self.account100 in self.group1.compute_account_ids)
        self.assertTrue(self.account200 in self.group2.compute_account_ids)

    def test_02_account_balance_hierarchy(self):
        # Generate the general ledger line
        res_data = self._get_report_lines(show_hierarchy=True)
        trial_balance = res_data["trial_balance"]
        check_receivable_account = self.check_account_in_report(
            self.account100.id, trial_balance
        )
        self.assertFalse(check_receivable_account)
        check_income_account = self.check_account_in_report(
            self.account200.id, trial_balance
        )
        self.assertFalse(check_income_account)

        # Add a move at the previous day of the first day of fiscal year
        # to check the initial balance
        self._add_move(
            date=self.previous_fy_date_end,
            receivable_debit=1000,
            receivable_credit=0,
            income_debit=0,
            income_credit=1000,
        )

        # Re Generate the trial balance line
        res_data = self._get_report_lines(show_hierarchy=True)
        trial_balance = res_data["trial_balance"]
        check_receivable_account = self.check_account_in_report(
            self.account100.id, trial_balance
        )
        self.assertTrue(check_receivable_account)
        check_income_account = self.check_account_in_report(
            self.account200.id, trial_balance
        )
        self.assertFalse(check_income_account)

        # Check the initial and final balance
        account_receivable_lines = self._get_account_lines(
            self.account100.id, trial_balance
        )
        group1_lines = self._get_group_lines(self.group1.id, trial_balance)

        self.assertEqual(account_receivable_lines["initial_balance"], 1000)
        self.assertEqual(account_receivable_lines["debit"], 0)
        self.assertEqual(account_receivable_lines["credit"], 0)
        self.assertEqual(account_receivable_lines["final_balance"], 1000)

        self.assertEqual(group1_lines["initial_balance"], 1000)
        self.assertEqual(group1_lines["debit"], 0)
        self.assertEqual(group1_lines["credit"], 0)
        self.assertEqual(group1_lines["final_balance"], 1000)

        # Add reversale move of the initial move the first day of fiscal year
        # to check the first day of fiscal year is not used
        # to compute the initial balance
        self._add_move(
            date=self.fy_date_start,
            receivable_debit=0,
            receivable_credit=1000,
            income_debit=1000,
            income_credit=0,
        )

        # Re Generate the trial balance line
        res_data = self._get_report_lines(show_hierarchy=True)
        trial_balance = res_data["trial_balance"]
        check_receivable_account = self.check_account_in_report(
            self.account100.id, trial_balance
        )
        self.assertTrue(check_receivable_account)
        check_income_account = self.check_account_in_report(
            self.account200.id, trial_balance
        )
        self.assertTrue(check_income_account)

        # Check the initial and final balance
        account_receivable_lines = self._get_account_lines(
            self.account100.id, trial_balance
        )
        account_income_lines = self._get_account_lines(
            self.account200.id, trial_balance
        )
        group1_lines = self._get_group_lines(self.group1.id, trial_balance)
        group2_lines = self._get_group_lines(self.group2.id, trial_balance)

        self.assertEqual(account_receivable_lines["initial_balance"], 1000)
        self.assertEqual(account_receivable_lines["debit"], 0)
        self.assertEqual(account_receivable_lines["credit"], 1000)
        self.assertEqual(account_receivable_lines["final_balance"], 0)

        self.assertEqual(account_income_lines["initial_balance"], 0)
        self.assertEqual(account_income_lines["debit"], 1000)
        self.assertEqual(account_income_lines["credit"], 0)
        self.assertEqual(account_income_lines["final_balance"], 1000)

        self.assertEqual(group1_lines["initial_balance"], 1000)
        self.assertEqual(group1_lines["debit"], 0)
        self.assertEqual(group1_lines["credit"], 1000)
        self.assertEqual(group1_lines["final_balance"], 0)

        self.assertEqual(group2_lines["initial_balance"], 0)
        self.assertEqual(group2_lines["debit"], 2000)
        self.assertEqual(group2_lines["credit"], 0)
        self.assertEqual(group2_lines["final_balance"], 2000)

        # Add another move at the end day of fiscal year
        # to check that it correctly used on report
        self._add_move(
            date=self.fy_date_end,
            receivable_debit=0,
            receivable_credit=1000,
            income_debit=1000,
            income_credit=0,
        )

        # Re Generate the trial balance line
        res_data = self._get_report_lines(show_hierarchy=True)
        trial_balance = res_data["trial_balance"]
        check_receivable_account = self.check_account_in_report(
            self.account100.id, trial_balance
        )
        self.assertTrue(check_receivable_account)
        check_income_account = self.check_account_in_report(
            self.account200.id, trial_balance
        )
        self.assertTrue(check_income_account)

        # Check the initial and final balance
        account_receivable_lines = self._get_account_lines(
            self.account100.id, trial_balance
        )
        account_income_lines = self._get_account_lines(
            self.account200.id, trial_balance
        )
        group1_lines = self._get_group_lines(self.group1.id, trial_balance)
        group2_lines = self._get_group_lines(self.group2.id, trial_balance)

        self.assertEqual(account_receivable_lines["initial_balance"], 1000)
        self.assertEqual(account_receivable_lines["debit"], 0)
        self.assertEqual(account_receivable_lines["credit"], 2000)
        self.assertEqual(account_receivable_lines["final_balance"], -1000)

        self.assertEqual(account_income_lines["initial_balance"], 0)
        self.assertEqual(account_income_lines["debit"], 2000)
        self.assertEqual(account_income_lines["credit"], 0)
        self.assertEqual(account_income_lines["final_balance"], 2000)

        self.assertEqual(group1_lines["initial_balance"], 1000)
        self.assertEqual(group1_lines["debit"], 0)
        self.assertEqual(group1_lines["credit"], 2000)
        self.assertEqual(group1_lines["final_balance"], -1000)

        self.assertEqual(group2_lines["initial_balance"], 0)
        self.assertEqual(group2_lines["debit"], 4000)
        self.assertEqual(group2_lines["credit"], 0)
        self.assertEqual(group2_lines["final_balance"], 4000)

    def test_03_partner_balance(self):
        # Generate the trial balance line
        res_data = self._get_report_lines(with_partners=True)
        total_amount = res_data["total_amount"]
        check_partner_receivable = self.check_partner_in_report(
            self.account100.id, self.partner.id, total_amount
        )
        self.assertFalse(check_partner_receivable)

        # Add a move at the previous day of the first day of fiscal year
        # to check the initial balance
        self._add_move(
            date=self.previous_fy_date_end,
            receivable_debit=1000,
            receivable_credit=0,
            income_debit=0,
            income_credit=1000,
        )

        # Re Generate the trial balance line
        res_data = self._get_report_lines(with_partners=True)
        total_amount = res_data["total_amount"]
        check_partner_receivable = self.check_partner_in_report(
            self.account100.id, self.partner.id, total_amount
        )
        self.assertTrue(check_partner_receivable)

        # Check the initial and final balance
        partner_lines = self._get_partner_lines(
            self.account100.id, self.partner.id, total_amount
        )

        self.assertEqual(partner_lines["initial_balance"], 1000)
        self.assertEqual(partner_lines["debit"], 0)
        self.assertEqual(partner_lines["credit"], 0)
        self.assertEqual(partner_lines["final_balance"], 1000)

        # Add reversale move of the initial move the first day of fiscal year
        # to check the first day of fiscal year is not used
        # to compute the initial balance
        self._add_move(
            date=self.fy_date_start,
            receivable_debit=0,
            receivable_credit=1000,
            income_debit=1000,
            income_credit=0,
        )

        # Re Generate the trial balance line
        res_data = self._get_report_lines(with_partners=True)
        total_amount = res_data["total_amount"]
        check_partner_receivable = self.check_partner_in_report(
            self.account100.id, self.partner.id, total_amount
        )
        self.assertTrue(check_partner_receivable)

        # Check the initial and final balance
        partner_lines = self._get_partner_lines(
            self.account100.id, self.partner.id, total_amount
        )

        self.assertEqual(partner_lines["initial_balance"], 1000)
        self.assertEqual(partner_lines["debit"], 0)
        self.assertEqual(partner_lines["credit"], 1000)
        self.assertEqual(partner_lines["final_balance"], 0)

        # Add another move at the end day of fiscal year
        # to check that it correctly used on report
        self._add_move(
            date=self.fy_date_end,
            receivable_debit=0,
            receivable_credit=1000,
            income_debit=1000,
            income_credit=0,
        )

        # Re Generate the trial balance line
        res_data = self._get_report_lines(with_partners=True)
        total_amount = res_data["total_amount"]
        check_partner_receivable = self.check_partner_in_report(
            self.account100.id, self.partner.id, total_amount
        )
        self.assertTrue(check_partner_receivable)

        # Check the initial and final balance
        partner_lines = self._get_partner_lines(
            self.account100.id, self.partner.id, total_amount
        )

        self.assertEqual(partner_lines["initial_balance"], 1000)
        self.assertEqual(partner_lines["debit"], 0)
        self.assertEqual(partner_lines["credit"], 2000)
        self.assertEqual(partner_lines["final_balance"], -1000)

    def test_04_undistributed_pl(self):
        # Add a P&L Move in the previous FY
        journal = self.env["account.journal"].search(
            [("company_id", "=", self.env.user.company_id.id)], limit=1
        )
        move_vals = {
            "journal_id": journal.id,
            "date": self.previous_fy_date_end,
            "line_ids": [
                (
                    0,
                    0,
                    {"debit": 0.0, "credit": 1000.0, "account_id": self.account300.id},
                ),
                (
                    0,
                    0,
                    {"debit": 1000.0, "credit": 0.0, "account_id": self.account100.id},
                ),
            ],
        }
        move = self.env["account.move"].create(move_vals)
        move.action_post()
        # Generate the trial balance line
        company = self.env.user.company_id
        trial_balance = self.env["trial.balance.report.wizard"].create(
            {
                "date_from": self.date_start,
                "date_to": self.date_end,
                "target_move": "posted",
                "hide_account_at_0": False,
                "show_hierarchy": False,
                "company_id": company.id,
                "fy_start_date": self.fy_date_start,
            }
        )
        data = trial_balance._prepare_report_data()
        res_data = self.env[
            "report.account_financial_report.trial_balance"
        ]._get_report_values(trial_balance, data)
        trial_balance = res_data["trial_balance"]

        check_unaffected_account = self.check_account_in_report(
            self.unaffected_account.id, trial_balance
        )
        self.assertTrue(check_unaffected_account)

        unaffected_lines = self._get_account_lines(
            self.unaffected_account.id, trial_balance
        )

        self.assertEqual(unaffected_lines["initial_balance"], -1000)
        self.assertEqual(unaffected_lines["debit"], 0)
        self.assertEqual(unaffected_lines["credit"], 0)
        self.assertEqual(unaffected_lines["final_balance"], -1000)
        # Add a P&L Move to the current FY
        journal = self.env["account.journal"].search(
            [("company_id", "=", self.env.user.company_id.id)], limit=1
        )
        move_vals = {
            "journal_id": journal.id,
            "date": self.date_start,
            "line_ids": [
                (
                    0,
                    0,
                    {"debit": 0.0, "credit": 1000.0, "account_id": self.account300.id},
                ),
                (
                    0,
                    0,
                    {"debit": 1000.0, "credit": 0.0, "account_id": self.account100.id},
                ),
            ],
        }
        move = self.env["account.move"].create(move_vals)
        move.action_post()
        # Re Generate the trial balance line
        trial_balance = self.env["trial.balance.report.wizard"].create(
            {
                "date_from": self.date_start,
                "date_to": self.date_end,
                "target_move": "posted",
                "hide_account_at_0": False,
                "show_hierarchy": False,
                "company_id": company.id,
                "fy_start_date": self.fy_date_start,
            }
        )
        data = trial_balance._prepare_report_data()
        res_data = self.env[
            "report.account_financial_report.trial_balance"
        ]._get_report_values(trial_balance, data)
        trial_balance = res_data["trial_balance"]
        # The unaffected earnings account is not affected by a journal entry
        # made to the P&L in the current fiscal year.
        check_unaffected_account = self.check_account_in_report(
            self.unaffected_account.id, trial_balance
        )
        self.assertTrue(check_unaffected_account)

        unaffected_lines = self._get_account_lines(
            self.unaffected_account.id, trial_balance
        )

        self.assertEqual(unaffected_lines["initial_balance"], -1000)
        self.assertEqual(unaffected_lines["debit"], 0)
        self.assertEqual(unaffected_lines["credit"], 0)
        self.assertEqual(unaffected_lines["final_balance"], -1000)
        # Add a Move including Unaffected Earnings to the current FY
        journal = self.env["account.journal"].search(
            [("company_id", "=", self.env.user.company_id.id)], limit=1
        )
        move_vals = {
            "journal_id": journal.id,
            "date": self.date_start,
            "line_ids": [
                (
                    0,
                    0,
                    {"debit": 0.0, "credit": 1000.0, "account_id": self.account110.id},
                ),
                (
                    0,
                    0,
                    {"debit": 1000.0, "credit": 0.0, "account_id": self.account100.id},
                ),
            ],
        }
        move = self.env["account.move"].create(move_vals)
        move.action_post()
        # Re Generate the trial balance line
        trial_balance = self.env["trial.balance.report.wizard"].create(
            {
                "date_from": self.date_start,
                "date_to": self.date_end,
                "target_move": "posted",
                "hide_account_at_0": False,
                "show_hierarchy": False,
                "company_id": company.id,
                "fy_start_date": self.fy_date_start,
            }
        )
        data = trial_balance._prepare_report_data()
        res_data = self.env[
            "report.account_financial_report.trial_balance"
        ]._get_report_values(trial_balance, data)
        trial_balance = res_data["trial_balance"]
        # The unaffected earnings account affected by a journal entry
        # made to the unaffected earnings in the current fiscal year.
        check_unaffected_account = self.check_account_in_report(
            self.unaffected_account.id, trial_balance
        )
        self.assertTrue(check_unaffected_account)

        unaffected_lines = self._get_account_lines(
            self.unaffected_account.id, trial_balance
        )

        self.assertEqual(unaffected_lines["initial_balance"], -1000)
        self.assertEqual(unaffected_lines["debit"], 0)
        self.assertEqual(unaffected_lines["credit"], 1000)
        self.assertEqual(unaffected_lines["final_balance"], -2000)

        # The totals for the Trial Balance are zero
        total_initial_balance = self._sum_all_accounts(trial_balance, "initial_balance")
        total_final_balance = self._sum_all_accounts(trial_balance, "ending_balance")
        total_debit = self._sum_all_accounts(trial_balance, "debit")
        total_credit = self._sum_all_accounts(trial_balance, "credit")

        self.assertEqual(total_initial_balance, 0)
        self.assertEqual(total_final_balance, 0)
        self.assertEqual(total_debit, total_credit)

    def test_05_all_accounts_loaded(self):
        kwargs = {
            "date_from": self.date_start,
            "date_to": self.date_end,
            "show_hierarchy": False,
        }
        check_all_accounts_loaded(
            self, wizard_model="trial.balance.report.wizard", **kwargs
        )

    def test_06_all_accounts_loaded_newid(self):
        all_accounts = (
            self.env["account.account"]
            .search([], order="code")
            .filtered(lambda acc: re.fullmatch(r"[0-9]+(\.[0-9]+)?", acc.code))
        )
        company = self.env.user.company_id
        trial_balance = self.env["trial.balance.report.wizard"].new(
            {
                "date_from": self.date_start,
                "date_to": self.date_end,
                "target_move": "posted",
                "hide_account_at_0": False,
                "show_hierarchy": False,
                "company_id": company.id,
                "fy_start_date": self.fy_date_start,
                "account_code_from": self.account001.id,
                "account_code_to": all_accounts[-1].id,
            }
        )
        trial_balance.on_change_account_range()
        # sets are needed because some codes are duplicated and
        # thus the length of all_accounts would be higher
        all_accounts_code_set = set()
        trial_balance_code_set = set()
        [all_accounts_code_set.add(account.code) for account in all_accounts]
        [
            trial_balance_code_set.add(account.code)
            for account in trial_balance.account_ids
        ]
        self.assertEqual(len(trial_balance_code_set), len(all_accounts_code_set))
        self.assertTrue(trial_balance_code_set == all_accounts_code_set)

    def test_07_account_group_search_logic(self):
        """Test the search implementation for account_ids on account.group
        using the accounts already created in setUpClass.
        """
        # 1. Create a group that matches the existing receivable account prefix
        # We take the first 3 digits of the existing account code as a prefix
        receivable_prefix = self.account100.code[:3]
        group_matching = self.env["account.group"].create(
            {
                "name": "Receivable Group",
                "code_prefix_start": receivable_prefix,
                "code_prefix_end": receivable_prefix,
                "company_id": self.env.company.id,
            }
        )

        # 2. Create a group with a prefix that definitely has no accounts
        group_empty = self.env["account.group"].create(
            {
                "name": "Empty Group",
                "code_prefix_start": "99999999",
                "code_prefix_end": "99999999",
                "company_id": self.env.company.id,
            }
        )

        # 3. Test 'in' operator with the setup account
        # This confirms the search method finds the group by its contained account ID
        groups_in = self.env["account.group"].search(
            [("account_ids", "in", self.account100.ids)]
        )
        self.assertIn(
            group_matching, groups_in, "Group should be found via its setup account ID"
        )
        self.assertNotIn(
            group_empty,
            groups_in,
            "Empty group should not match the receivable account",
        )

        # 4. Test 'not in' operator
        groups_not_in = self.env["account.group"].search(
            [("account_ids", "not in", self.account100.ids)]
        )
        self.assertNotIn(
            group_matching,
            groups_not_in,
            "Matching group should be excluded when testing 'not in'",
        )
        self.assertIn(
            group_empty,
            groups_not_in,
            "Empty group should be included when excluding the matching account",
        )

        # 5. Test '=' False  (Search for groups with NO accounts)
        # This triggers the 'not value' branch of the _search_account_ids function
        empty_groups = self.env["account.group"].search([("account_ids", "=", False)])
        self.assertIn(
            group_empty,
            empty_groups,
            "The group with prefix 999 should be considered empty",
        )
        self.assertNotIn(
            group_matching,
            empty_groups,
            "The matching group should not appear in empty search",
        )

        # 6. Test '!=' False (Search for groups with AT LEAST one account)
        filled_groups = self.env["account.group"].search([("account_ids", "!=", False)])
        self.assertIn(
            group_matching,
            filled_groups,
            "The matching group should be returned as 'set'",
        )
        self.assertNotIn(
            group_empty,
            filled_groups,
            "The empty group should not be returned as 'set'",
        )

        # 7. Test 'ilike' (Contains search)
        with self.assertRaises(NotImplementedError):
            self.env["account.group"].search(
                [("account_ids", "ilike", self.account100.name)]
            )

        # 8. Test 'child_of'
        with self.assertRaises(NotImplementedError):
            self.env["account.group"].search(
                [("account_ids", "child_of", self.account100.id)]
            )

    def test_08_hide_account_without_moves(self):
        # Initial balance in the receivable account, no moves in the period
        self._add_move(
            date=self.previous_fy_date_end,
            receivable_debit=1000,
            receivable_credit=0,
            income_debit=0,
            income_credit=1000,
        )
        # Moves in the period only in the income and unaffected earnings accounts
        self._add_move(
            date=self.date_start,
            receivable_debit=0,
            receivable_credit=0,
            income_debit=500,
            income_credit=0,
            unaffected_debit=0,
            unaffected_credit=500,
        )
        trial_balance = self._get_report_lines()["trial_balance"]
        self.assertTrue(self.check_account_in_report(self.account100.id, trial_balance))
        self.assertTrue(self.check_account_in_report(self.account200.id, trial_balance))

        trial_balance = self._get_report_lines(hide_account_without_moves=True)[
            "trial_balance"
        ]
        self.assertFalse(
            self.check_account_in_report(self.account100.id, trial_balance)
        )
        self.assertTrue(self.check_account_in_report(self.account200.id, trial_balance))
        self.assertTrue(
            self.check_account_in_report(self.unaffected_account.id, trial_balance)
        )

        # Same behaviour with partner details (only receivable/payable accounts)
        total_amount = self._get_report_lines(with_partners=True)["total_amount"]
        self.assertTrue(
            self.check_partner_in_report(
                self.account100.id, self.partner.id, total_amount
            )
        )
        total_amount = self._get_report_lines(
            with_partners=True, hide_account_without_moves=True
        )["total_amount"]
        self.assertNotIn(self.account100.id, total_amount)

    def _add_lines_move(self, date, lines):
        """Post a move with the given (account, debit, credit, vals) lines."""
        journal = self.env["account.journal"].search(
            [("company_id", "=", self.env.user.company_id.id)], limit=1
        )
        move = self.env["account.move"].create(
            {
                "journal_id": journal.id,
                "date": date,
                "line_ids": [
                    Command.create(
                        dict(
                            vals,
                            account_id=account.id,
                            debit=debit,
                            credit=credit,
                        )
                    )
                    for account, debit, credit, vals in lines
                ],
            }
        )
        move.action_post()
        return move

    def _create_accounts_without_moves_case(self, vals=None):
        """Two accounts of Group 1: one with only an initial balance of 1000
        and its counterpart, with an initial balance of -1000 and 500 in the
        period. Hiding the first one must not change any total."""
        vals = vals or {}
        account_initial = self._create_account_account(
            {"code": "150", "name": "Account 150", "account_type": "asset_current"}
        )
        account_period = self._create_account_account(
            {"code": "160", "name": "Account 160", "account_type": "asset_current"}
        )
        self._add_lines_move(
            self.previous_fy_date_end,
            [
                (account_initial, 1000, 0, vals),
                (account_period, 0, 1000, vals),
            ],
        )
        self._add_lines_move(
            self.date_start,
            [
                (account_period, 500, 0, vals),
                (self.account201, 0, 500, {}),
            ],
        )
        return account_initial, account_period

    def test_09_hide_account_without_moves_hierarchy(self):
        account_initial, account_period = self._create_accounts_without_moves_case()
        all_lines = self._get_report_lines(show_hierarchy=True)["trial_balance"]
        hidden_lines = self._get_report_lines(
            show_hierarchy=True, hide_account_without_moves=True
        )["trial_balance"]
        self.assertTrue(self.check_account_in_report(account_initial.id, all_lines))
        self.assertFalse(self.check_account_in_report(account_initial.id, hidden_lines))
        self.assertTrue(self.check_account_in_report(account_period.id, hidden_lines))
        # The group still includes the balance of the hidden account
        group1_lines = self._get_group_lines(self.group1.id, hidden_lines)
        self.assertEqual(group1_lines, self._get_group_lines(self.group1.id, all_lines))
        self.assertEqual(
            group1_lines["final_balance"] - group1_lines["initial_balance"], 500
        )
        self.assertEqual(
            self._get_account_lines(account_initial.id, all_lines)["initial_balance"],
            1000,
        )

    def test_10_hide_account_without_moves_grouped_by(self):
        plan = self.env["account.analytic.plan"].create({"name": "Plan"})
        analytic_account = self.env["account.analytic.account"].create(
            {"name": "Analytic", "plan_id": plan.id}
        )
        account_initial, account_period = self._create_accounts_without_moves_case(
            {"analytic_distribution": {str(analytic_account.id): 100}}
        )
        all_res = self._get_report_lines(grouped_by="analytic_account")
        hidden_res = self._get_report_lines(
            grouped_by="analytic_account", hide_account_without_moves=True
        )
        # The totals still include the balance of the hidden account
        for f_name in ("initial_balance", "debit", "credit", "ending_balance"):
            self.assertEqual(
                hidden_res["total_amount_grouped"][f_name],
                all_res["total_amount_grouped"][f_name],
            )
        all_ids = {
            line["id"]
            for item in all_res["trial_balance_grouped"]
            for line in item["account_data"]
        }
        hidden_ids = set()
        for item in hidden_res["trial_balance_grouped"]:
            hidden_ids |= {line["id"] for line in item["account_data"]}
            all_item = next(
                i for i in all_res["trial_balance_grouped"] if i["id"] == item["id"]
            )
            self.assertEqual(item["ending_balance"], all_item["ending_balance"])
        self.assertIn(account_initial.id, all_ids)
        self.assertNotIn(account_initial.id, hidden_ids)
        self.assertIn(account_period.id, hidden_ids)

    def test_11_hide_account_without_moves_keeps_partners(self):
        partner_initial = self.env["res.partner"].create({"name": "Initial"})
        partner_period = self.env["res.partner"].create({"name": "Period"})
        self._add_lines_move(
            self.previous_fy_date_end,
            [
                (self.account100, 200, 0, {"partner_id": partner_initial.id}),
                (self.account201, 0, 200, {}),
            ],
        )
        self._add_lines_move(
            self.date_start,
            [
                (self.account100, 100, 0, {"partner_id": partner_period.id}),
                (self.account201, 0, 100, {}),
            ],
        )
        total_amount = self._get_report_lines(
            with_partners=True, hide_account_without_moves=True
        )["total_amount"]
        # Both partners are shown, so they add up to the balance of the account
        for partner in (partner_initial, partner_period):
            self.assertTrue(
                self.check_partner_in_report(
                    self.account100.id, partner.id, total_amount
                )
            )
        partners_total = sum(
            values["ending_balance"]
            for key, values in total_amount[self.account100.id].items()
            if isinstance(key, int)
        )
        self.assertEqual(
            partners_total, total_amount[self.account100.id]["ending_balance"]
        )

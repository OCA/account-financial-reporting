// Copyright 2026 Tecnativa - Adasat Torres
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
import {Component, onWillStart, useState} from "@odoo/owl";
import {formatDate, parseDate} from "@web/core/l10n/dates";
import {Pager} from "@web/core/pager/pager";
import {formatMonetary} from "@web/views/fields/formatters";
import {useService} from "@web/core/utils/hooks";

export class AccountReportMoveLines extends Component {
    static template = "account_financial_report.AccountReportMoveLines";
    static components = {
        Pager,
    };
    static props = {
        row: Object,
        key: String,
        title: {
            type: String,
            optional: true,
        },
    };

    get title() {
        return this.props.title || "";
    }

    get currencyId() {
        return this.props.row.currencyId || null;
    }

    get totalDebit() {
        return this.state.totalDebit;
    }

    get totalCredit() {
        return this.state.totalCredit;
    }

    get totalRecords() {
        return this.state.pagination.totalRecords;
    }

    get filteredRecords() {
        return this.state.records;
    }

    get pagination() {
        return this.state.pagination;
    }

    setup() {
        super.setup();
        this.orm = useService("orm");
        this.ui = useService("ui");
        this.action = useService("action");
        this._totalCredit = 0.0;
        this.state = useState({
            totalDebit: 0.0,
            totalCredit: 0.0,
            totalRecords: 0,
            records: [],
            pagination: {offset: 0, limit: 10, totalRecords: 0},
        });
        onWillStart(async () => {
            await this._load_data();
        });
    }

    async _load_data() {
        this.ui.block();
        try {
            const [records, totals] = await Promise.all([
                this.orm.searchRead(
                    "account.move.line",
                    this._loadDataDomain(),
                    this._loadDataFields(),
                    {
                        limit: this.state.pagination.limit,
                        offset: this.state.pagination.offset,
                    }
                ),
                this.orm.formattedReadGroup(
                    "account.move.line",
                    this._loadDataDomain(),
                    ["account_id"],
                    ["debit:sum", "credit:sum", "__count"]
                ),
            ]);
            Object.assign(this.state.pagination, {totalRecords: totals[0].__count});
            Object.assign(this.state, {
                records: records,
                totalDebit: totals[0]["debit:sum"],
                totalCredit: totals[0]["credit:sum"],
            });
        } finally {
            this.ui.unblock();
        }
    }

    _loadDataDomain() {
        return (
            this.props.row.values.filter((value) => value.key === this.props.key)[0]
                .domain || []
        );
    }

    _loadDataFields() {
        return [
            "id",
            "date",
            "name",
            "debit",
            "credit",
            "journal_id",
            "account_id",
            "move_id",
        ];
    }

    formatMonetary(value, currencyId) {
        return formatMonetary(value, {currencyId: currencyId});
    }

    formatDate(value) {
        return formatDate(parseDate(value));
    }

    async onPagerUpdate({offset, limit}) {
        Object.assign(this.state.pagination, {offset, limit});
        const records = await this.orm.searchRead(
            "account.move.line",
            this._loadDataDomain(),
            this._loadDataFields(),
            {
                limit: this.state.pagination.limit,
                offset: this.state.pagination.offset,
            }
        );
        Object.assign(this.state, {records: records});
    }

    openMove(moveId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "account.move",
            res_id: moveId,
            views: [[false, "form"]],
        });
    }
}

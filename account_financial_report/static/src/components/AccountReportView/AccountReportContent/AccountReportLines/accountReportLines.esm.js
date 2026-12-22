// Copyright 2026 Tecnativa - Adasat Torres
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
import {Component, t, useProps} from "@odoo/owl";
import {formatDate, parseDate} from "@web/core/l10n/dates";
import {_t} from "@web/core/l10n/translation";
import {formatMonetary} from "@web/views/fields/formatters";
import {useService} from "@web/core/utils/hooks";

export class AccountReportLines extends Component {
    static template = "account_financial_report.AccountReportLines";
    props = useProps({
        row: t.object(),
        columns: t.array(t.object()),
    });

    setup() {
        this.action = useService("action");
    }

    get columns() {
        return this.props.columns;
    }
    get row() {
        return this.props.row;
    }

    currentRow(column) {
        return this.row.values.find((val) => val.key === column.key);
    }

    formatValue(value, type, currencyId) {
        if (value === undefined || value === null || value === false) {
            return "";
        }
        switch (type) {
            case "date":
                return formatDate(parseDate(value));
            case "monetary":
                return formatMonetary(value, {currencyId: currencyId});
            default:
                return value;
        }
    }

    openRecords(model, domain) {
        if (model && domain) {
            return this.action.doAction({
                type: "ir.actions.act_window",
                name: _t("Journal Items"),
                res_model: model,
                domain,
                views: [[false, "list"]],
                target: "current",
            });
        }
    }

    openRecord(model, resId) {
        if (model && resId) {
            this.action.doAction({
                type: "ir.actions.act_window",
                name: _t("Record"),
                res_model: model,
                res_id: resId,
                views: [[false, "form"]],
                target: "current",
            });
        }
    }
}

// Copyright 2026 Tecnativa - Adasat Torres
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
import {Component, onWillStart, proxy, usePlugin, useProps} from "@odoo/owl";
import {AccountReportContent} from "./AccountReportContent/accountReportContent.esm";
import {AccountReportHeader} from "./AccountReportHeader/accountReportHeader.esm";
import {Layout} from "@web/search/layout";
import {UIPlugin} from "@web/core/ui/ui_plugin";
import {getReportController} from "./AccountReportController/reportControllerLoader.esm";
import {registry} from "@web/core/registry";
import {standardActionServiceProps} from "@web/webclient/actions/action_plugin";
import {useService} from "@web/core/utils/hooks";

export class AccountReportView extends Component {
    static template = "account_financial_report.AccountReportView";
    props = useProps({...standardActionServiceProps});
    static components = {
        AccountReportHeader,
        AccountReportContent,
        Layout,
    };

    setup() {
        this.orm = useService("orm");
        this.ui = usePlugin(UIPlugin);
        this.action = useService("action");
        this.reportState = proxy({
            exportReport: this.exportReport.bind(this),
            exporting: false,
            pagination: {
                offset: 0,
                limit: 10,
            },
        });
        this.params = this.props.action.params;
        onWillStart(async () => await this.loadReport());
    }

    async exportReport(format) {
        const methods = {
            pdf: "button_export_pdf",
            xlsx: "button_export_xlsx",
        };
        if (!methods[format] || this.reportState.exporting) {
            return;
        }
        this.reportState.exporting = true;
        try {
            const action = await this.orm.call(
                this.params.model,
                methods[format],
                [[this.params.active_id]],
                {context: this.props.action.context || {}}
            );
            await this.action.doAction(action);
        } finally {
            this.reportState.exporting = false;
        }
    }

    async loadReport() {
        this.ui.block();
        try {
            const datas = await this.orm.call(
                this.params.report_model,
                "get_report_values",
                [[this.params.active_id], this.params.data]
            );
            const [vals] = await Promise.all([this._prepareVals(datas)]);
            Object.assign(this.reportState, vals);
        } finally {
            this.ui.unblock();
        }
    }

    async _prepareVals(datas) {
        const Controller = getReportController(
            this.params.report_type,
            datas,
            this.params
        );
        return await Controller.adapt();
    }
}

registry.category("actions").add("account_report_view", AccountReportView);

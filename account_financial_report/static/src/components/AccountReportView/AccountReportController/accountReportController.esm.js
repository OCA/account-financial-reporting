// Copyright 2026 Tecnativa - Adasat Torres
// License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).
export class AccountReportController {
    constructor(datas, params = {}) {
        this.datas = datas;
        this.params = params;
    }

    async adapt() {
        const rows = this.getRows();
        return {
            ...this.extraData(),
            header: this.getHeader(),
            columns: this.getColumns(),
            rows,
            sidebarAccounts: this.getSidebarAccounts(rows),
            filters: this.getFilters(),
        };
    }

    getHeader() {
        throw new Error("ReportAdapter.getHeader() must be implemented");
    }

    getColumns() {
        throw new Error("ReportAdapter.getColumns() must be implemented");
    }

    getRows() {
        throw new Error("ReportAdapter.getRows() must be implemented");
    }

    getFilters() {
        throw new Error("ReportAdapter.getFilters() must be implemented");
    }

    getSidebarAccounts() {
        return [];
    }

    /**
     * Whether the column is visible in the report options of the wizard.
     * The report values carry a `<expression_label>_visible` key for each
     * configurable column; a column without that key is always visible.
     *
     * @param {String} expressionLabel
     * @returns {Boolean}
     */
    isColumnVisible(expressionLabel) {
        return this.datas[`${expressionLabel}_visible`] !== false;
    }

    extraData() {
        return {};
    }
}

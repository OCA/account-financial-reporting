import {registry} from "@web/core/registry";

const pickDateRange = () => [
    {
        content: "Type a date range of the date_range module",
        trigger: ".o_field_widget[name=date_range_id] input",
        run: "edit Tour range",
    },
    {
        content: "Pick the date range",
        trigger: ".o-autocomplete--dropdown-item:contains(Tour range)",
        run: "click",
    },
];

const tickCheckbox = (name) => ({
    content: `Tick ${name}`,
    trigger: `.o_field_widget[name=${name}] input`,
    run: "click",
});

const openReport = (rowsTrigger = "table tbody td") => [
    {
        content: "Open the report view from the wizard",
        trigger: "button[name=button_export_html]",
        run: "click",
    },
    {
        content: "The report view is rendered",
        trigger: rowsTrigger,
    },
];

const exportXlsx = () => [
    {
        content: "Export the report to XLSX",
        trigger: "button[title='Export XLSX']",
        run: "click",
    },
    {
        content: "No error dialog after the export",
        trigger: "body:not(:has(.o_error_dialog))",
    },
];

const openLinkedRecords = (target) => [
    {
        content: "Open the records behind a value of the report",
        trigger: "table tbody td button.btn-link",
        run: "click",
    },
    {
        content: "The linked records are open",
        trigger: target,
    },
];

const addTour = (name, steps) =>
    registry
        .category("web_tour.tours")
        .add(`account_financial_report_${name}`, {steps: () => steps});

addTour("trial_balance_html", [
    ...pickDateRange(),
    tickCheckbox("show_hierarchy"),
    ...openReport(),
    {
        content: "Open the account sidebar",
        trigger: "button:contains(Accounts)",
        run: "click",
    },
    {
        content: "Search an account in the sidebar",
        trigger: "input[type=search][placeholder^='Search accounts']",
        run: "edit Tour",
    },
    {
        content: "The sidebar lists the parent account",
        trigger: ".o_account_sidebar_link",
    },
    ...exportXlsx(),
    {
        content: "Open the parent account of the hierarchy",
        trigger: "table td button.btn-link:contains(Tour parent)",
        run: "click",
    },
    {
        content: "The account form opens",
        trigger: ".o_form_view",
    },
]);

addTour("trial_balance_analytic_html", [
    ...pickDateRange(),
    {
        content: "Open the grouping choices",
        trigger: ".o_field_widget[name=grouped_by] input.o_select_menu_toggler",
        run: "click",
    },
    {
        content: "Group the trial balance by analytic account",
        trigger: ".o_select_menu_item:contains(Analytic Account)",
        run: "click",
    },
    ...openReport(),
    {
        content: "The analytic account is a section of the report",
        trigger: "details:contains(Tour analytic)",
    },
    ...exportXlsx(),
]);

addTour("general_ledger_html", [
    ...openReport(),
    ...exportXlsx(),
    ...openLinkedRecords(".o_list_view, .o_form_view"),
]);

addTour("journal_ledger_html", [...pickDateRange(), ...openReport(), ...exportXlsx()]);

addTour("journal_ledger_columns_html", [
    ...pickDateRange(),
    ...openReport(),
    {
        content: "The visible columns are shown",
        trigger: "table thead th:contains(Debit)",
    },
    {
        content: "The column hidden in the report options is not shown",
        trigger: "body:not(:has(table thead th:contains(Taxes)))",
    },
]);

addTour("open_items_columns_html", [
    tickCheckbox("receivable_accounts_only"),
    ...openReport(),
    {
        content: "The visible columns are shown",
        trigger: "table thead th:contains(Residual)",
    },
    {
        content: "The column hidden in the report options is not shown",
        trigger: "body:not(:has(table thead th:contains(Journal)))",
    },
]);

addTour("open_items_html", [
    tickCheckbox("receivable_accounts_only"),
    ...openReport(),
    ...exportXlsx(),
    ...openLinkedRecords(".o_form_view, .o_list_view"),
]);

addTour("aged_partner_balance_html", [
    tickCheckbox("receivable_accounts_only"),
    tickCheckbox("show_move_line_details"),
    ...openReport(),
    ...exportXlsx(),
    ...openLinkedRecords(".o_list_view, .o_form_view"),
]);

addTour("vat_report_html", [
    ...pickDateRange(),
    tickCheckbox("tax_detail"),
    ...openReport("button[title='Export XLSX']"),
    ...exportXlsx(),
]);

addTour("vat_report_taxgroups_html", [
    ...pickDateRange(),
    {
        content: "Base the report on the tax groups",
        trigger: ".o_field_widget[name=based_on] input[data-value=taxgroups]",
        run: "click",
    },
    tickCheckbox("tax_detail"),
    ...openReport(),
    ...openLinkedRecords(".o_list_view"),
]);

addTour("age_report_configuration", [
    {
        content: "The aged partner configuration list opens",
        trigger: ".o_list_view",
    },
    {
        content: "Create a configuration",
        trigger:
            ".o_list_button_add, .o_control_panel_main_buttons button:contains(New)",
        run: "click",
    },
    {
        content: "The configuration form opens",
        trigger: ".o_form_view",
    },
]);

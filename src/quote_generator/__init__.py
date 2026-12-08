"""Quote Generator Pro: catalog, pricing, quotes, comparison, follow-ups, export."""
from .catalog import Catalog, Product
from .compare import Comparison, LineDifference, QuoteSummary, compare_quotes, format_comparison_table
from .export import export_csv, export_csv_to_file, export_markdown, export_markdown_to_file
from .followup import FOLLOWUP_OFFSETS, Reminder, due_reminders, next_reminder, schedule_reminders
from .pricing import (
    AmountDiscountRule,
    PricingResult,
    QuantityDiscountRule,
    calculate_totals,
    quantize_money,
)
from .quote import Quote, QuoteLine, QuoteNumberGenerator, QuoteStatus, create_quote

__version__ = "1.0.0"

__all__ = [
    "AmountDiscountRule",
    "Catalog",
    "Comparison",
    "FOLLOWUP_OFFSETS",
    "LineDifference",
    "PricingResult",
    "Product",
    "QuantityDiscountRule",
    "Quote",
    "QuoteLine",
    "QuoteNumberGenerator",
    "QuoteStatus",
    "QuoteSummary",
    "Reminder",
    "calculate_totals",
    "compare_quotes",
    "create_quote",
    "due_reminders",
    "export_csv",
    "export_csv_to_file",
    "export_markdown",
    "export_markdown_to_file",
    "format_comparison_table",
    "next_reminder",
    "quantize_money",
    "schedule_reminders",
]

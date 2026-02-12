"""AWS Cost Explorer tools for the Strands Agent.

Provides tools to query AWS Cost Explorer API for cost analysis,
forecasting, and service-level cost breakdowns.
"""

import json
from datetime import datetime, timedelta

import boto3
from strands import tool


def _get_ce_client():
    """Create a Cost Explorer client."""
    return boto3.client("ce", region_name="us-east-1")


def _format_currency(amount: str, unit: str = "USD") -> str:
    """Format a cost amount as currency."""
    try:
        value = float(amount)
        return f"${value:,.2f} {unit}"
    except (ValueError, TypeError):
        return f"{amount} {unit}"


@tool
def get_cost_and_usage(
    start_date: str,
    end_date: str,
    granularity: str = "MONTHLY",
) -> str:
    """Get AWS cost and usage data for a specified time period.

    Retrieves total cost and usage metrics from AWS Cost Explorer,
    grouped by AWS service. Use this to understand overall spending.

    Args:
        start_date: Start date in YYYY-MM-DD format (e.g., 2025-01-01)
        end_date: End date in YYYY-MM-DD format (e.g., 2025-02-01)
        granularity: Time granularity - DAILY, MONTHLY, or HOURLY
    """
    client = _get_ce_client()

    try:
        response = client.get_cost_and_usage(
            TimePeriod={"Start": start_date, "End": end_date},
            Granularity=granularity,
            Metrics=["UnblendedCost", "UsageQuantity"],
            GroupBy=[{"Type": "DIMENSION", "Key": "SERVICE"}],
        )

        results = []
        for period in response["ResultsByTime"]:
            period_start = period["TimePeriod"]["Start"]
            period_end = period["TimePeriod"]["End"]
            results.append(f"\n--- Period: {period_start} to {period_end} ---")

            total_cost = 0.0
            services = []
            for group in period["Groups"]:
                service_name = group["Keys"][0]
                cost = float(group["Metrics"]["UnblendedCost"]["Amount"])
                unit = group["Metrics"]["UnblendedCost"]["Unit"]
                if cost > 0.0:
                    services.append((service_name, cost, unit))
                    total_cost += cost

            # Sort by cost descending
            services.sort(key=lambda x: x[1], reverse=True)
            for service_name, cost, unit in services:
                results.append(f"  {service_name}: {_format_currency(str(cost), unit)}")

            results.append(f"  ** Total: {_format_currency(str(total_cost))} **")

        return "\n".join(results)

    except Exception as e:
        return f"Error querying Cost Explorer: {str(e)}"


@tool
def get_cost_forecast(
    start_date: str,
    end_date: str,
    granularity: str = "MONTHLY",
    metric: str = "UNBLENDED_COST",
) -> str:
    """Get AWS cost forecast for a future time period.

    Predicts future AWS spending based on historical usage patterns.
    The start_date must be in the future (today or later).

    Args:
        start_date: Forecast start date in YYYY-MM-DD format (must be today or future)
        end_date: Forecast end date in YYYY-MM-DD format
        granularity: Time granularity - DAILY or MONTHLY
        metric: Cost metric - UNBLENDED_COST, BLENDED_COST, NET_UNBLENDED_COST, or NET_AMORTIZED_COST
    """
    client = _get_ce_client()

    try:
        response = client.get_cost_forecast(
            TimePeriod={"Start": start_date, "End": end_date},
            Granularity=granularity,
            Metric=metric,
        )

        total = response.get("Total", {})
        total_amount = total.get("Amount", "N/A")
        total_unit = total.get("Unit", "USD")

        results = [f"Cost Forecast ({metric}):"]
        results.append(
            f"  Predicted Total: {_format_currency(total_amount, total_unit)}"
        )
        results.append(f"  Period: {start_date} to {end_date}\n")

        for item in response.get("ForecastResultsByTime", []):
            period_start = item["TimePeriod"]["Start"]
            period_end = item["TimePeriod"]["End"]
            mean = item.get("MeanValue", "N/A")
            results.append(f"  {period_start} - {period_end}: {_format_currency(mean)}")

            prediction_interval = item.get("PredictionIntervalLowerBound"), item.get(
                "PredictionIntervalUpperBound"
            )
            if prediction_interval[0] and prediction_interval[1]:
                results.append(
                    f"    (Range: {_format_currency(prediction_interval[0])} "
                    f"- {_format_currency(prediction_interval[1])})"
                )

        return "\n".join(results)

    except Exception as e:
        return f"Error getting cost forecast: {str(e)}"


@tool
def get_cost_by_service(
    start_date: str,
    end_date: str,
    service_name: str = "",
) -> str:
    """Get detailed cost breakdown for a specific AWS service or all services.

    Provides daily cost breakdown for detailed analysis.
    Optionally filter by a specific AWS service name.

    Args:
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format
        service_name: AWS service name to filter (e.g., 'Amazon EC2', 'Amazon S3'). Leave empty for all services.
    """
    client = _get_ce_client()

    try:
        params = {
            "TimePeriod": {"Start": start_date, "End": end_date},
            "Granularity": "DAILY",
            "Metrics": ["UnblendedCost", "UsageQuantity"],
            "GroupBy": [{"Type": "DIMENSION", "Key": "SERVICE"}],
        }

        if service_name:
            params["Filter"] = {
                "Dimensions": {
                    "Key": "SERVICE",
                    "Values": [service_name],
                }
            }

        response = client.get_cost_and_usage(**params)

        results = []
        grand_total = 0.0

        for period in response["ResultsByTime"]:
            date = period["TimePeriod"]["Start"]
            for group in period["Groups"]:
                svc = group["Keys"][0]
                cost = float(group["Metrics"]["UnblendedCost"]["Amount"])
                if cost > 0.0:
                    results.append(f"  {date} | {svc}: {_format_currency(str(cost))}")
                    grand_total += cost

        header = f"Cost by service"
        if service_name:
            header += f" (filtered: {service_name})"
        header += f" from {start_date} to {end_date}:"
        results.insert(0, header)
        results.append(f"\n  ** Grand Total: {_format_currency(str(grand_total))} **")

        return "\n".join(results)

    except Exception as e:
        return f"Error getting cost by service: {str(e)}"


@tool
def get_cost_by_tag(
    start_date: str,
    end_date: str,
    tag_key: str,
) -> str:
    """Get AWS costs grouped by a specific cost allocation tag.

    Useful for understanding costs per project, team, or environment
    when cost allocation tags are configured.

    Args:
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format
        tag_key: The cost allocation tag key to group by (e.g., 'Project', 'Environment', 'Team')
    """
    client = _get_ce_client()

    try:
        response = client.get_cost_and_usage(
            TimePeriod={"Start": start_date, "End": end_date},
            Granularity="MONTHLY",
            Metrics=["UnblendedCost"],
            GroupBy=[{"Type": "TAG", "Key": tag_key}],
        )

        results = [f"Cost grouped by tag '{tag_key}' ({start_date} to {end_date}):"]

        for period in response["ResultsByTime"]:
            period_start = period["TimePeriod"]["Start"]
            results.append(f"\n  Period: {period_start}")
            for group in period["Groups"]:
                tag_value = group["Keys"][0]
                if not tag_value or tag_value == f"{tag_key}$":
                    tag_value = "(untagged)"
                cost = float(group["Metrics"]["UnblendedCost"]["Amount"])
                if cost > 0.0:
                    results.append(f"    {tag_value}: {_format_currency(str(cost))}")

        return "\n".join(results)

    except Exception as e:
        return f"Error getting cost by tag: {str(e)}"


@tool
def get_available_services(
    start_date: str,
    end_date: str,
) -> str:
    """Get a list of all AWS services that have incurred costs in the given period.

    Useful for understanding which services are being used before drilling
    down into specific service costs.

    Args:
        start_date: Start date in YYYY-MM-DD format
        end_date: End date in YYYY-MM-DD format
    """
    client = _get_ce_client()

    try:
        response = client.get_dimension_values(
            TimePeriod={"Start": start_date, "End": end_date},
            Dimension="SERVICE",
        )

        services = [dv["Value"] for dv in response.get("DimensionValues", [])]
        services.sort()

        results = [f"AWS services with costs from {start_date} to {end_date}:"]
        for svc in services:
            results.append(f"  - {svc}")
        results.append(f"\nTotal: {len(services)} services")

        return "\n".join(results)

    except Exception as e:
        return f"Error getting available services: {str(e)}"

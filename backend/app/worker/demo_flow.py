"""Small Prefect flow for validating a local Prefect setup."""

from prefect import flow, get_run_logger, task


@task(name="greet", retries=1, retry_delay_seconds=1)
def greet(name: str) -> str:
    """Return a greeting and write a visible task log."""
    logger = get_run_logger()
    message = f"Hello, {name}! Prefect task ran successfully."
    logger.info(message)
    return message


@flow(name="prefect-demo", log_prints=True)
def prefect_demo(name: str = "agenda-housing") -> str:
    """Run one task so flow and task states are visible in the Prefect UI."""
    logger = get_run_logger()
    logger.info("Starting the Prefect demo flow")
    result = greet(name)
    logger.info("Task result: %s", result)
    return result


if __name__ == "__main__":
    prefect_demo()

"""Run the Agritech agent pod: `python -m agritech.agents`.

Host, port and log level come from the pod's configuration.yaml, as in
Fred's own pod, so the chart's configuration is the only place they are set.
"""

import uvicorn
from fred_runtime.app import load_agent_pod_config


def main() -> None:
    config = load_agent_pod_config()
    uvicorn.run(
        "agritech.agents.main:create_app",
        factory=True,
        host=config.app.host,
        port=config.app.port,
        log_level=config.app.log_level,
        limit_concurrency=config.app.limit_concurrency,
    )


if __name__ == "__main__":
    main()

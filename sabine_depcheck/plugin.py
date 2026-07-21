"""
Sabine DepCheck Plugin — OWASP Dependency Check.
Implements the SabineToolPlugin protocol.
Signed: SmokerGreenOG
"""
from pathlib import Path

from sabine_tool_api import (
    ToolMetadata, ToolRequest, ToolResult, ToolStatus,
    ExternalDependency, InstallationMode, SabineToolPlugin,
)

_DEPCHECK_DEP = ExternalDependency(
    dependency_id="depcheck",
    display_name="OWASP Dependency-Check",
    executable_names=("dependency-check.bat", "dependency-check.sh"),
    environment_variables=(),
    supported_versions=">=12.0.0",
    installation_mode=InstallationMode.MANAGED_BINARY,
    official_sources=("https://github.com/dependency-check/DependencyCheck/releases",),
)

METADATA = ToolMetadata(
    tool_id="depcheck",
    display_name="OWASP Dependency-Check",
    plugin_version="1.0.0",
    operations=("scan", "version"),
    supported_platforms=("windows", "linux", "macos"),
    requires_network=True,
    executes_external_code=True,
    dependencies=(_DEPCHECK_DEP,),
)


def probe() -> ToolStatus:
    """Check whether dependency-check is installed."""
    from sabine_depcheck.wrapper import _DEPCHECK
    if _DEPCHECK.exists():
        return ToolStatus(
            dependency_id="depcheck",
            available=True,
            path=_DEPCHECK,
            version=None,
            supported=True,
        )
    return ToolStatus(
        dependency_id="depcheck",
        available=False,
        reason="Dependency-Check not installed. Install via Sabine Core dependency manager.",
    )


def execute(request: ToolRequest) -> ToolResult:
    """Dispatch an operation to the appropriate handler."""
    if request.operation == "scan":
        return _scan(request)
    elif request.operation == "version":
        return _get_version()
    return ToolResult(
        success=False, tool_id="depcheck", operation=request.operation,
        error_code="UNKNOWN_OPERATION",
        error_message=f"Unknown operation: {request.operation}",
    )


def _scan(request: ToolRequest) -> ToolResult:
    from sabine_depcheck.wrapper import scan as depcheck_scan

    status = probe()
    if not status.available:
        return ToolResult(
            success=False, tool_id="depcheck", operation="scan",
            error_code="TOOL_UNAVAILABLE",
            error_message=status.reason or "Dependency-Check not installed",
        )

    project_path = request.arguments.get("project_path", "")
    output_format = request.arguments.get("output_format", "JSON")

    if not project_path or not Path(project_path).exists():
        return ToolResult(
            success=False, tool_id="depcheck", operation="scan",
            error_code="INVALID_INPUT",
            error_message=f"Project not found: {project_path}",
        )

    result = depcheck_scan(project_path, output_format=output_format)
    if result.get("success"):
        return ToolResult(
            success=True, tool_id="depcheck", operation="scan",
            data=result,
        )
    return ToolResult(
        success=False, tool_id="depcheck", operation="scan",
        error_code="EXECUTION_ERROR",
        error_message=result.get("error", "Scan failed"),
    )


def _get_version() -> ToolResult:
    from sabine_depcheck.wrapper import version as depcheck_version
    return ToolResult(
        success=True, tool_id="depcheck", operation="version",
        data={"version": depcheck_version()},
    )


def cancel(request_id: str) -> bool:
    return False


def cleanup() -> None:
    pass


# ─── Plugin class (entry-point factory) ───

class DepCheckPlugin:
    """SabineToolPlugin implementation for OWASP Dependency-Check."""

    metadata: ToolMetadata = METADATA

    def probe(self) -> ToolStatus:
        return probe()

    def execute(self, request: ToolRequest) -> ToolResult:
        return execute(request)

    def cancel(self, request_id: str) -> bool:
        return cancel(request_id)

    def cleanup(self) -> None:
        cleanup()


def create_plugin() -> DepCheckPlugin:
    """Entry-point factory. Returns a configured DepCheckPlugin instance."""
    return DepCheckPlugin()

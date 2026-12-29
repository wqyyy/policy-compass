#!/usr/bin/env python3
"""Filter the fixed matter reminder workbook without third-party packages."""

from __future__ import annotations

import argparse
import json
import posixpath
import re
import sys
import zipfile
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from xml.etree import ElementTree


DATA_AS_OF = "2026-12-07"
WORKBOOK_NAME = "1207-2026年度兑现中事项情况统计.xlsx"
TEST_RECIPIENT = {"name": "王翰", "department": "综合处"}

MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"

REQUIRED_HEADERS = (
    "序号",
    "事项名称",
    "部门",
    "事项类型",
    "开始申报日期",
    "结束申报日期",
    "目前流程节点",
    "完成期限",
    "已结束申报天数(工作日)",
)

DATE_FORMAT_IDS = set(range(14, 23)) | {27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 45, 46, 47} | set(
    range(50, 59)
)


def _column_index(cell_reference: str) -> int:
    letters = re.match(r"[A-Za-z]+", cell_reference)
    if not letters:
        raise ValueError(f"工作表单元格地址异常：{cell_reference}")
    index = 0
    for char in letters.group(0).upper():
        index = index * 26 + ord(char) - ord("A") + 1
    return index - 1


def _read_shared_strings(archive: zipfile.ZipFile) -> list[str]:
    try:
        root = ElementTree.fromstring(archive.read("xl/sharedStrings.xml"))
    except KeyError:
        return []
    values = []
    for item in root.findall(f"{{{MAIN_NS}}}si"):
        values.append("".join(node.text or "" for node in item.iter(f"{{{MAIN_NS}}}t")))
    return values


def _date_style_indexes(archive: zipfile.ZipFile) -> set[int]:
    try:
        root = ElementTree.fromstring(archive.read("xl/styles.xml"))
    except KeyError:
        return set()

    custom_formats = {}
    custom_root = root.find(f"{{{MAIN_NS}}}numFmts")
    if custom_root is not None:
        for item in custom_root:
            format_code = item.attrib.get("formatCode", "")
            if re.search(r"[ymd]", re.sub(r'"[^"]*"|\\.', "", format_code), re.IGNORECASE):
                custom_formats[int(item.attrib["numFmtId"])] = True

    date_styles = set()
    cell_formats = root.find(f"{{{MAIN_NS}}}cellXfs")
    if cell_formats is not None:
        for index, item in enumerate(cell_formats):
            num_format_id = int(item.attrib.get("numFmtId", "0"))
            if num_format_id in DATE_FORMAT_IDS or custom_formats.get(num_format_id):
                date_styles.add(index)
    return date_styles


def _sheet_xml_path(archive: zipfile.ZipFile) -> str:
    workbook = ElementTree.fromstring(archive.read("xl/workbook.xml"))
    sheet = workbook.find(f".//{{{MAIN_NS}}}sheet")
    if sheet is None:
        raise ValueError("XLSX 中没有工作表")
    relationship_id = sheet.attrib.get(f"{{{REL_NS}}}id")
    if not relationship_id:
        raise ValueError("XLSX 工作表缺少关系标识")

    relationships = ElementTree.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    for relationship in relationships.findall(f"{{{PKG_REL_NS}}}Relationship"):
        if relationship.attrib.get("Id") == relationship_id:
            target = relationship.attrib.get("Target", "")
            if target.startswith("/"):
                return target.lstrip("/")
            return posixpath.normpath(posixpath.join("xl", target))
    raise ValueError("XLSX 中找不到首个工作表的文件")


def _cell_value(cell: ElementTree.Element, shared_strings: list[str], date_styles: set[int]) -> Any:
    cell_type = cell.attrib.get("t", "")
    if cell_type == "inlineStr":
        return "".join(node.text or "" for node in cell.iter(f"{{{MAIN_NS}}}t"))

    value_node = cell.find(f"{{{MAIN_NS}}}v")
    if value_node is None or value_node.text is None:
        return ""
    raw_value = value_node.text

    if cell_type == "s":
        try:
            return shared_strings[int(raw_value)]
        except (IndexError, ValueError) as exc:
            raise ValueError("XLSX 共享字符串索引异常") from exc
    if cell_type == "b":
        return raw_value == "1"
    if cell_type in {"str", "e"}:
        return raw_value

    try:
        numeric_value = float(raw_value)
    except ValueError:
        return raw_value

    style_index = int(cell.attrib.get("s", "0"))
    if style_index in date_styles:
        date_value = datetime(1899, 12, 30) + timedelta(days=numeric_value)
        if date_value.time().hour == 0 and date_value.time().minute == 0 and date_value.time().second == 0:
            return date_value.date().isoformat()
        return date_value.isoformat(sep=" ", timespec="seconds")
    if numeric_value.is_integer():
        return int(numeric_value)
    return numeric_value


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "是" if value else "否"
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def _integer(value: Any) -> int | None:
    text_value = _text(value)
    if not text_value:
        return None
    match = re.fullmatch(r"\s*(\d+(?:\.0+)?)\s*", text_value)
    if not match:
        return None
    return int(float(match.group(1)))


def _deadline_workdays(value: Any) -> int | None:
    match = re.search(r"(\d+(?:\.0+)?)", _text(value))
    return int(float(match.group(1))) if match else None


def load_records(workbook_path: Path | str | None = None) -> list[dict[str, Any]]:
    """Read the first worksheet and map records by the workbook's column labels."""
    path = Path(workbook_path) if workbook_path else Path(__file__).resolve().parents[1] / "data" / WORKBOOK_NAME
    if not path.is_file():
        raise FileNotFoundError(f"找不到事项统计表：{path}")

    try:
        with zipfile.ZipFile(path) as archive:
            shared_strings = _read_shared_strings(archive)
            date_styles = _date_style_indexes(archive)
            sheet_root = ElementTree.fromstring(archive.read(_sheet_xml_path(archive)))
    except (zipfile.BadZipFile, ElementTree.ParseError, KeyError) as exc:
        raise ValueError("事项统计表不是可读取的 XLSX 文件") from exc

    rows = sheet_root.findall(f".//{{{MAIN_NS}}}sheetData/{{{MAIN_NS}}}row")
    header_values = None
    records = []

    for row in rows:
        cells = {}
        for cell in row.findall(f"{{{MAIN_NS}}}c"):
            column_index = _column_index(cell.attrib.get("r", ""))
            cells[column_index] = _cell_value(cell, shared_strings, date_styles)

        if header_values is None:
            candidate = {_text(value).strip(): index for index, value in cells.items()}
            if all(header in candidate for header in REQUIRED_HEADERS):
                header_values = candidate
            continue

        if not any(_text(value) for value in cells.values()):
            continue

        values = {header: cells.get(header_values[header], "") for header in REQUIRED_HEADERS}
        matter_name = _text(values["事项名称"])
        if not matter_name:
            continue

        elapsed_workdays = _integer(values["已结束申报天数(工作日)"])
        deadline_workdays = _deadline_workdays(values["完成期限"])
        flow_node = _text(values["目前流程节点"])
        records.append(
            {
                "source_row": int(row.attrib.get("r", len(records) + 2)),
                "source_serial": _text(values["序号"]),
                "matter_name": matter_name,
                "department": _text(values["部门"]),
                "matter_type": _text(values["事项类型"]),
                "application_start_date": _text(values["开始申报日期"]),
                "application_end_date": _text(values["结束申报日期"]),
                "current_flow_node": flow_node,
                "completion_deadline": _text(values["完成期限"]),
                "completion_deadline_workdays": deadline_workdays,
                "elapsed_workdays": _text(values["已结束申报天数(工作日)"]),
                "elapsed_workdays_value": elapsed_workdays,
                "overdue": (
                    elapsed_workdays > deadline_workdays
                    if elapsed_workdays is not None
                    and deadline_workdays is not None
                    and "无申报" not in flow_node
                    else None
                ),
            }
        )

    if header_values is None:
        raise ValueError("事项统计表缺少首版所需的列标题")
    if not records:
        raise ValueError("事项统计表中没有事项记录")
    return records


def _base_match(
    record: dict[str, Any],
    departments: list[str],
    matter_types: list[str],
    nodes: list[str],
    name_contains: str | None,
) -> bool:
    if departments and record["department"] not in departments:
        return False
    if matter_types and record["matter_type"] not in matter_types:
        return False
    if nodes and record["current_flow_node"] not in nodes:
        return False
    if name_contains and name_contains.casefold() not in record["matter_name"].casefold():
        return False
    return True


def filter_records(
    records: list[dict[str, Any]],
    *,
    departments: list[str] | None = None,
    matter_types: list[str] | None = None,
    nodes: list[str] | None = None,
    name_contains: str | None = None,
    min_workdays: int | None = None,
    max_workdays: int | None = None,
    overdue_only: bool = False,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    departments = departments or []
    matter_types = matter_types or []
    nodes = nodes or []
    numeric_filter_active = min_workdays is not None or max_workdays is not None or overdue_only
    matched = []
    unknown = []

    for record in records:
        if not _base_match(record, departments, matter_types, nodes, name_contains):
            continue

        elapsed = record["elapsed_workdays_value"]
        deadline = record["completion_deadline_workdays"]
        no_application = "无申报" in record["current_flow_node"]

        if overdue_only:
            if no_application:
                continue
            if elapsed is None or deadline is None:
                unknown.append(record)
                continue
            if elapsed <= deadline:
                continue
        elif numeric_filter_active and elapsed is None:
            unknown.append(record)
            continue

        if min_workdays is not None and (elapsed is None or elapsed < min_workdays):
            continue
        if max_workdays is not None and (elapsed is None or elapsed > max_workdays):
            continue
        matched.append(record)

    return matched, unknown


def summarize(records: list[dict[str, Any]]) -> dict[str, Any]:
    elapsed_values = [record["elapsed_workdays_value"] for record in records if record["elapsed_workdays_value"] is not None]
    node_counts = Counter(record["current_flow_node"] for record in records)
    return {
        "data_as_of": DATA_AS_OF,
        "source_file": WORKBOOK_NAME,
        "record_count": len(records),
        "missing_or_unreadable_workdays_count": sum(
            record["elapsed_workdays_value"] is None for record in records
        ),
        "overdue_count": sum(record["overdue"] is True for record in records),
        "no_application_count": sum("无申报" in record["current_flow_node"] for record in records),
        "min_elapsed_workdays": min(elapsed_values) if elapsed_values else None,
        "max_elapsed_workdays": max(elapsed_values) if elapsed_values else None,
        "departments": sorted({record["department"] for record in records}),
        "matter_types": dict(sorted(Counter(record["matter_type"] for record in records).items())),
        "current_flow_nodes": dict(sorted(node_counts.items())),
        "test_recipient": TEST_RECIPIENT,
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="筛选固定事项统计表并生成京办提醒候选清单")
    parser.add_argument("--workbook", type=Path, help=argparse.SUPPRESS)
    subparsers = parser.add_subparsers(dest="command", required=True)
    subparsers.add_parser("summary", help="查看数据统计日和字段覆盖情况")

    filter_parser = subparsers.add_parser("filter", help="按条件筛选事项")
    filter_parser.add_argument("--department", action="append", default=[])
    filter_parser.add_argument("--matter-type", action="append", default=[])
    filter_parser.add_argument("--node", action="append", default=[])
    filter_parser.add_argument("--contains")
    filter_parser.add_argument("--min-workdays", type=int)
    filter_parser.add_argument("--max-workdays", type=int)
    filter_parser.add_argument("--overdue-only", action="store_true")
    filter_parser.add_argument("--include-unknown", action="store_true")
    filter_parser.add_argument("--all", action="store_true", dest="all_records")
    filter_parser.add_argument("--limit", type=int, default=100)
    return parser


def _output_filter(args: argparse.Namespace, records: list[dict[str, Any]]) -> dict[str, Any]:
    if args.min_workdays is not None and args.min_workdays < 0:
        raise ValueError("--min-workdays 必须大于或等于 0")
    if args.max_workdays is not None and args.max_workdays < 0:
        raise ValueError("--max-workdays 必须大于或等于 0")
    if args.min_workdays is not None and args.max_workdays is not None and args.min_workdays > args.max_workdays:
        raise ValueError("--min-workdays 不能大于 --max-workdays")
    if args.limit < 1 or args.limit > 500:
        raise ValueError("--limit 必须在 1 到 500 之间")

    has_filter = any(
        (
            args.department,
            args.matter_type,
            args.node,
            args.contains,
            args.min_workdays is not None,
            args.max_workdays is not None,
            args.overdue_only,
        )
    )
    if not has_filter and not args.all_records:
        raise ValueError("请至少指定一个筛选条件；查看全表时显式使用 --all")

    matched, unknown = filter_records(
        records,
        departments=args.department,
        matter_types=args.matter_type,
        nodes=args.node,
        name_contains=args.contains,
        min_workdays=args.min_workdays,
        max_workdays=args.max_workdays,
        overdue_only=args.overdue_only,
    )
    returned = matched[: args.limit]
    unknown_returned = unknown[: args.limit] if args.include_unknown else []
    return {
        "data_as_of": DATA_AS_OF,
        "source_file": WORKBOOK_NAME,
        "criteria": {
            "department": args.department,
            "matter_type": args.matter_type,
            "current_flow_node": args.node,
            "matter_name_contains": args.contains,
            "min_workdays_inclusive": args.min_workdays,
            "max_workdays_inclusive": args.max_workdays,
            "overdue_only": args.overdue_only,
        },
        "matched_count": len(matched),
        "returned_count": len(returned),
        "truncated": len(matched) > len(returned),
        "unknown_workdays_count": len(unknown),
        "unknown_records_returned": len(unknown_returned),
        "test_recipient": TEST_RECIPIENT,
        "records": returned,
        "unknown_workdays_records": unknown_returned,
    }


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    try:
        records = load_records(args.workbook)
        result = summarize(records) if args.command == "summary" else _output_filter(args, records)
    except (FileNotFoundError, ValueError, zipfile.BadZipFile) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 2

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

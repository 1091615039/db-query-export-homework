import { QueryResult } from "../types/query";

export type ExportFormat = "csv" | "json";

const normalizeValue = (value: unknown): unknown => {
  if (value === null || value === undefined) return null;
  if (value instanceof Date) return value.toISOString();
  if (Array.isArray(value)) return value.map(normalizeValue);
  if (typeof value === "object") {
    return Object.fromEntries(
      Object.entries(value as Record<string, unknown>).map(([key, item]) => [
        key,
        normalizeValue(item),
      ])
    );
  }
  return value;
};

const csvCell = (value: unknown): string => {
  const normalized = normalizeValue(value);
  if (normalized === null) return "";
  const text =
    typeof normalized === "object"
      ? JSON.stringify(normalized)
      : String(normalized);
  return /[",\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
};

export const serializeQueryResult = (
  result: QueryResult,
  format: ExportFormat
): string => {
  if (format === "json") {
    return JSON.stringify(
      {
        sql: result.sql,
        rowCount: result.rowCount,
        executionTimeMs: result.executionTimeMs,
        columns: result.columns,
        rows: result.rows.map((row) => normalizeValue(row)),
      },
      null,
      2
    );
  }

  const headers = result.columns.map((column) => column.name);
  const lines = [headers.map(csvCell).join(",")];
  for (const row of result.rows) {
    lines.push(headers.map((header) => csvCell(row[header])).join(","));
  }

  // The BOM lets Microsoft Excel recognize UTF-8 Chinese text reliably.
  return `\uFEFF${lines.join("\r\n")}\r\n`;
};

export const createExportFilename = (
  databaseName: string,
  format: ExportFormat,
  now = new Date()
): string => {
  const safeDatabase = databaseName.replace(/[^A-Za-z0-9_-]+/g, "_") || "query";
  const timestamp = now.toISOString().replace(/[-:]/g, "").replace(/\.\d{3}Z$/, "Z");
  return `${safeDatabase}_${timestamp}.${format}`;
};

export const downloadBlob = (blob: Blob, filename: string): void => {
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
};

export const downloadQueryResult = (
  result: QueryResult,
  databaseName: string,
  format: ExportFormat
): void => {
  const content = serializeQueryResult(result, format);
  const mediaType = format === "csv" ? "text/csv;charset=utf-8" : "application/json;charset=utf-8";
  downloadBlob(new Blob([content], { type: mediaType }), createExportFilename(databaseName, format));
};

export const filenameFromDisposition = (value?: string): string | null => {
  if (!value) return null;
  const utf8Match = value.match(/filename\*=UTF-8''([^;]+)/i);
  if (utf8Match?.[1]) return decodeURIComponent(utf8Match[1]);
  const fallbackMatch = value.match(/filename="?([^";]+)"?/i);
  return fallbackMatch?.[1] || null;
};

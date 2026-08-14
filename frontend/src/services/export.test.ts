import { describe, expect, it } from "vitest";
import { createExportFilename, filenameFromDisposition, serializeQueryResult } from "./export";
import { QueryResult } from "../types/query";

const result: QueryResult = {
  columns: [
    { name: "id", dataType: "integer" },
    { name: "name", dataType: "text" },
    { name: "note", dataType: "text" },
  ],
  rows: [
    { id: 1, name: "张三", note: 'contains, comma and "quote"' },
    { id: 2, name: "Alice", note: null },
  ],
  rowCount: 2,
  executionTimeMs: 18,
  sql: "SELECT * FROM users",
};

describe("query result export", () => {
  it("serializes RFC-compatible CSV with a UTF-8 BOM", () => {
    const csv = serializeQueryResult(result, "csv");

    expect(csv.charCodeAt(0)).toBe(0xfeff);
    expect(csv).toContain("id,name,note\r\n");
    expect(csv).toContain('1,张三,"contains, comma and ""quote"""');
    expect(csv).toContain("2,Alice,\r\n");
  });

  it("serializes JSON with query metadata and rows", () => {
    const payload = JSON.parse(serializeQueryResult(result, "json"));

    expect(payload.rowCount).toBe(2);
    expect(payload.sql).toBe("SELECT * FROM users");
    expect(payload.rows[0].name).toBe("张三");
  });

  it("creates safe deterministic filenames", () => {
    const filename = createExportFilename(
      "training database",
      "csv",
      new Date("2026-08-14T03:04:05.000Z")
    );

    expect(filename).toBe("training_database_20260814T030405Z.csv");
  });

  it("reads UTF-8 filenames from content disposition", () => {
    expect(
      filenameFromDisposition(
        "attachment; filename=demo.csv; filename*=UTF-8''demo_20260814.csv"
      )
    ).toBe("demo_20260814.csv");
  });
});

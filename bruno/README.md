# Bruno API Docs

This collection documents the FastAPI endpoints in this project.

## Files

- `Auth/Register.bru`
- `Auth/Login.bru`
- `CSV/Upload CSV.bru`
- `CSV/Perform Operation - Dedup.bru`
- `CSV/Perform Operation - Unique.bru`
- `CSV/Perform Operation - Filter.bru`
- `CSV/Task Status.bru`
- `CSV/Access Processed-csv.bru`
- `environments/local.bru`

## Environment Variables

Defined in `environments/local.bru`:

- `baseUrl` (default: `http://127.0.0.1:8000`)
- `accessToken`
- `fileId`
- `taskId`
- `processedFileLink`
- `csv`
- `uniqueColumn`
- `filterColumn`
- `filterValue`

## Execution Order

1. Run **Register** (or skip if user already exists)
2. Run **Login** (stores `accessToken`)
3. Run **Upload CSV** (stores `fileId`)
4. Run one of the **Perform Operation** requests (stores `taskId`)
5. Run **Task Status** until status is `SUCCESS` or `FAILURE` (stores `processedFileLink` and `csv` on success)
6. Run **Access Processed CSV** to view the generated CSV

## Notes

- CSV endpoints require `Authorization: Bearer <token>`.
- Upload request uses `@file(../sample.csv)` by default. Change this path if needed.
- **Access Processed CSV** reads `processedFileLink` from the environment. If missing, it falls back to `baseUrl + /api/processed/{{csv}}`.

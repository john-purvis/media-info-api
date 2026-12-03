## Endpoints

| Path | Method | Purpose | Success | Errors | Access |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `/register` | POST | Create user account | 201 | 400 | public |
| `/login` | POST | Get auth token | 200 | 400, 401 | public |
| `/profile` | GET | Get personal profile | 200 | 400, 401 | logged in only |
| `/media` | GET | List media | 200 | 400, 401 | public |
| | POST | Create media | 201 | 400, 401, 403 | logged in only |
| `/media<id>` | GET | Get media by ID | 200 | 400, 401, 404 | public |
| | PUT | Update media by ID | 200 | 400, 401, 403, 404 | logged in only |
| | PATCH | Update media by ID | 200 | 400, 401, 403, 404 | logged in only |
| | DELETE | Delete media by ID | 204 | 400, 401, 403, 404 | logged in only |
| `/search` | GET | Search by data in body | 200 | 400, 401, 404 | public |

"logged in only" (Bearer <Authkey> required)


## Status codes

| Status | Meaning |
| :--- | :--- |
| 200 | OK |
| 201 | Created |
| 204 | No Content / Deleted |
| 400 | Bad Request / Missing Data |
| 401 | Unauthorized / Unauthenticated |
| 403 | Forbidden / No Access |
| 422 | Unprocessable Entity |
| 429 | Too Many Requests |
| 500 | Internal Server Error |
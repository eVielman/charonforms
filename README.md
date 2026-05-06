# CharonForms

CharonForms is a lightweight, self-hosted form ingestion service designed to collect and store form submissions from multiple independent projects (e.g., landing pages, pre-registration forms).

## Features

- **Multi-Project Isolation**: Each project has its own API key and can only access its own data.
- **Honeypot Protection**: Built-in protection against automated bot submissions.
- **Flexible Payloads**: Accepts any JSON or Form-encoded data.
- **SQLite Persistence**: Data is stored in a single file, easily backed up via Docker volumes.
- **Master Admin Control**: A master API key allows management of projects and global data access.

## Quick Start

### 1. Deploy with Docker Compose

Create a `docker-compose.yml` (or use the one provided) and run:

```bash
docker-compose up -d
```

By default, the service will be available at `http://localhost:8000`.

### 2. Configure the Master Admin Key

The master key is defined in your `docker-compose.yml` under environment variables:
```yaml
environment:
  - ADMIN_API_KEY=your_master_secret_key
```

## Usage Guide

### 1. Create a Project
Before a site can submit data, the Master Admin must create a project to generate your API keys.

```bash
curl -X POST "http://localhost:8000/admin/projects/?project_id=my-landing-page&name=Marketing%20Site" \
  -H "x-api-key: your_master_secret_key"
```
**Response:**
```json
{
  "project_id": "my-landing-page",
  "public_api_key": "pub_...", 
  "private_api_key": "priv_...",
  "name": "Marketing Site",
  "is_active": true
}
```

- **Public Key (`pub_...`)**: **Write-Only.** Use this in your landing pages/frontend scripts. It can only submit forms.
- **Private Key (`priv_...`)**: **Read/Write.** Keep this secret. Use it to retrieve submissions or perform backend integrations.

### 2. Submit Form Data
Integrate your frontend using the **Public Key**.

```bash
curl -X POST "http://localhost:8000/submit?project_id=my-landing-page" \
  -H "x-api-key: pub_generated_key" \
  -H "Content-Type: application/json" \
  -d '{"name": "John Doe"}'
```

### 3. Retrieve Submissions
Retrieve submissions using the **Private Key**.

```bash
curl -H "x-api-key: priv_generated_key" http://localhost:8000/submissions
```

### 4. Honeypot Protection
To enable spam protection, add any of these hidden fields to your form. If they are filled by a bot, the submission will be silently ignored (returns success but not saved).
- `_honeypot`
- `website`
- `extra_info`

## API Reference

All requests and responses use **JSON** format.

### Headers

| Header | Description | Required |
| :--- | :--- | :--- |
| `x-api-key` | Your Master, Public, or Private API Key | Yes |
| `Content-Type` | `application/json` (or `application/x-www-form-urlencoded` for submits) | Yes |

---

### Public/Project Endpoints

#### `POST /submit`
Submit new form data. Works with **Public** or **Private** keys.

- **Query Parameters**:
    - `project_id` (string, required): The unique identifier for your project.
- **Request Headers**:
    - `x-api-key`: Your project's Public or Private key.
- **Request Body**: JSON object containing any fields you want to save.
- **Response** (200 OK):
  ```json
  {
    "status": "ok"
  }
  ```

#### `GET /submissions`
List submissions for your project. Requires **Private** key.

- **Request Headers**:
    - `x-api-key`: Your project's Private key.
- **Response** (200 OK):
  ```json
  [
    {
      "id": 1,
      "project_id": "my-site",
      "payload": { "name": "John", "email": "john@example.com" },
      "created_at": "2024-05-05T12:00:00",
      "ip_address": "127.0.0.1"
    }
  ]
  ```

---

### Admin Endpoints (Master Key Required)

#### `POST /admin/projects/`
Create a new project and generate keys.

- **Query Parameters**:
    - `project_id` (string, required): A unique slug for the project (e.g. `client-a`).
    - `name` (string, required): A human-readable name.
- **Response** (200 OK):
  ```json
  {
    "id": 1,
    "project_id": "client-a",
    "public_api_key": "pub_...",
    "private_api_key": "priv_...",
    "name": "Client A",
    "is_active": true
  }
  ```

#### `GET /admin/projects/`
List all projects in the system.
- **Response**: Array of Project objects (see above for structure).

#### `DELETE /admin/projects/{project_id}`
Delete a project and all its configuration.
- **Response**: `{"status": "ok"}`

## Development & Testing

To run tests locally:
1. Install dependencies: `pip install -r requirements.txt`
2. Run pytest: `pytest`

## License
MIT

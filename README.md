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
Before a site can submit data, the Master Admin must create a project to generate a unique API key.

```bash
curl -X POST "http://localhost:8000/admin/projects/?project_id=my-landing-page&name=Marketing%20Site" \
  -H "x-api-key: your_master_secret_key"
```
**Response:**
```json
{
  "project_id": "my-landing-page",
  "api_key": "generated_project_api_key",
  "name": "Marketing Site",
  "is_active": true
}
```

### 2. Submit Form Data
Integrate your frontend by sending a POST request to `/submit`.

**Using JSON:**
```bash
curl -X POST "http://localhost:8000/submit?project_id=my-landing-page" \
  -H "x-api-key: generated_project_api_key" \
  -H "Content-Type: application/json" \
  -d '{"name": "John Doe", "email": "john@example.com", "message": "Hello!"}'
```

**Using HTML Form (Traditional):**
```html
<form action="http://localhost:8000/submit?project_id=my-landing-page" method="POST">
  <input type="hidden" name="x-api-key" value="generated_project_api_key"> <!-- Note: Usually handled via JS to keep headers clean -->
  <input type="text" name="name">
  <input type="email" name="email">
  <button type="submit">Send</button>
</form>
```
*Tip: For landing pages, it is recommended to use a small JS snippet to send the API key in the header `x-api-key` to keep the key out of the URL/body if possible.*

### 3. Retrieve Submissions
A project owner can retrieve their submissions using their specific API key.

```bash
curl -H "x-api-key: generated_project_api_key" http://localhost:8000/submissions
```

### 4. Honeypot Protection
To enable spam protection, add any of these hidden fields to your form. If they are filled by a bot, the submission will be silently ignored (returns success but not saved).
- `_honeypot`
- `website`
- `extra_info`

## API Reference

### Public/Project Endpoints
- `POST /submit?project_id={id}`: Submit new form data.
- `GET /submissions`: List submissions for the authenticated project.
- `GET /submissions/{id}`: Get a specific submission.

### Admin Endpoints (Master Key Required)
- `POST /admin/projects/`: Create a new project.
- `GET /admin/projects/`: List all registered projects.
- `DELETE /admin/projects/{project_id}`: Remove a project.
- `GET /submissions`: View ALL submissions from ALL projects.

## Development & Testing

To run tests locally:
1. Install dependencies: `pip install -r requirements.txt`
2. Run pytest: `pytest`

## License
MIT

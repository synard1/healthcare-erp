# Radiology API Documentation

## Overview

The Radiology API provides endpoints for managing radiology orders, worklist, PACS studies, and reports within the Hospital ERP system.

## Base URL

```
https://your-hospital-erp.com/api/radiology
```

## Authentication

All endpoints require JWT authentication with hospital context:

```http
Authorization: Bearer <jwt-token>
X-Hospital-ID: <hospital-id>
```

## Endpoints

### Orders Management

#### Get Radiology Orders

```http
GET /orders
```

**Query Parameters:**
- `skip` (integer): Number of records to skip (default: 0)
- `limit` (integer): Maximum number of records to return (default: 100)
- `patient_id` (string): Filter by patient ID
- `status` (string): Filter by order status

**Response:**
```json
[
  {
    "id": "uuid",
    "accession_number": "ACC-20250305-001",
    "patient_id": "P001",
    "patient_name": "John Doe",
    "order_status": "CREATED",
    "modality": "CT",
    "priority": "ROUTINE",
    "created_at": "2025-03-05T08:30:00Z"
  }
]
```

#### Create Radiology Order

```http
POST /orders
```

**Request Body:**
```json
{
  "accession_number": "ACC-20250305-001",
  "patient_id": "P001",
  "patient_name": "John Doe",
  "patient_dob": "1980-01-15",
  "patient_sex": "M",
  "modality": "CT",
  "priority": "ROUTINE"
}
```

**Required Permissions:** `radiology:orders:create`

#### Get Specific Order

```http
GET /orders/{order_id}
```

#### Update Order

```http
PUT /orders/{order_id}
```

### DICOM Worklist

#### Get Worklist for Modality

```http
GET /worklist/{modality}
```

**Query Parameters:**
- `ae_title` (string): Filter by AE Title
- `worklist_date` (date): Date for worklist (default: today)

**Response:**
```json
[
  {
    "id": "uuid",
    "accession_number": "ACC-20250305-001",
    "patient_id": "P001",
    "patient_name": "John Doe",
    "modality": "CT",
    "sps_status": "SCHEDULED",
    "scheduled_at": "2025-03-05T10:00:00Z"
  }
]
```

### PACS Studies

#### Get PACS Studies

```http
GET /pacs/studies
```

**Query Parameters:**
- `patient_id` (string): Filter by patient ID
- `study_date` (date): Filter by study date
- `skip` (integer): Number of records to skip
- `limit` (integer): Maximum records to return

**Response:**
```json
[
  {
    "id": "uuid",
    "study_instance_uid": "1.2.3.4.5.6.7.8.9",
    "patient_id": "P001",
    "patient_name": "John Doe",
    "study_date": "2025-03-05",
    "number_of_series": 3,
    "number_of_instances": 150
  }
]
```

#### Get Specific Study

```http
GET /pacs/studies/{study_instance_uid}
```

### Reports Management

#### Get Radiology Reports

```http
GET /reports
```

**Query Parameters:**
- `patient_id` (string): Filter by patient ID
- `status` (string): Filter by report status
- `skip` (integer): Number of records to skip
- `limit` (integer): Maximum records to return

**Response:**
```json
[
  {
    "id": "uuid",
    "report_id": "RPT-20250305-001",
    "patient_id": "P001",
    "patient_name": "John Doe",
    "report_status": "DRAFT",
    "report_type": "CT Abdomen",
    "created_at": "2025-03-05T10:30:00Z"
  }
]
```

#### Create Report

```http
POST /reports
```

**Request Body:**
```json
{
  "patient_id": "P001",
  "patient_name": "John Doe",
  "study_instance_uid": "1.2.3.4.5.6.7.8.9",
  "report_type": "CT Abdomen",
  "report_body": "Normal findings..."
}
```

**Required Permissions:** `radiology:reports:create`

#### Sign Report

```http
PUT /reports/{report_id}/sign
```

**Required Permissions:** `radiology:reports:sign`

### Statistics

#### Get Daily Statistics

```http
GET /stats/daily
```

**Query Parameters:**
- `stats_date` (date): Date for statistics (default: today)

**Response:**
```json
{
  "date": "2025-03-05",
  "total_files": 245,
  "total_size_gb": 15.8,
  "files_by_modality": {
    "CT": 120,
    "MRI": 80,
    "XRAY": 45
  }
}
```

## Status Codes

- `200` - Success
- `400` - Bad Request (missing hospital context)
- `401` - Unauthorized
- `403` - Forbidden (insufficient permissions)
- `404` - Not Found
- `422` - Validation Error

## Data Models

### Radiology Order

| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Unique identifier |
| hospital_id | UUID | Hospital context |
| accession_number | String | Unique accession number |
| patient_id | String | Patient identifier |
| patient_name | String | Patient full name |
| patient_dob | Date | Patient date of birth |
| patient_sex | String | Patient gender |
| modality | String | Imaging modality |
| order_status | String | Order status (CREATED, SCHEDULED, etc.) |
| priority | String | Priority level |

### Worklist Item

| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Unique identifier |
| accession_number | String | Accession number |
| patient_id | String | Patient identifier |
| patient_name | String | Patient name |
| modality | String | Imaging modality |
| sps_status | String | Scheduled Procedure Step status |
| study_instance_uid | String | DICOM Study Instance UID |

### PACS Study

| Field | Type | Description |
|-------|------|-------------|
| study_instance_uid | String | DICOM Study Instance UID |
| patient_id | String | Patient identifier |
| patient_name | String | Patient name |
| study_date | Date | Study date |
| number_of_series | Integer | Number of series in study |
| number_of_instances | Integer | Total number of instances |

## Permissions

| Permission | Description |
|------------|-------------|
| `radiology:orders:view` | View radiology orders |
| `radiology:orders:create` | Create radiology orders |
| `radiology:orders:edit` | Edit radiology orders |
| `radiology:worklist:view` | View DICOM worklist |
| `radiology:pacs:access` | Access PACS studies |
| `radiology:reports:view` | View radiology reports |
| `radiology:reports:create` | Create radiology reports |
| `radiology:reports:sign` | Sign radiology reports |

## Error Responses

### Missing Hospital Context

```json
{
  "detail": "Hospital context is required for this endpoint"
}
```

### Insufficient Permissions

```json
{
  "detail": "Permission 'radiology:orders:create' required"
}
```

### Validation Error

```json
{
  "detail": [
    {
      "loc": ["body", "accession_number"],
      "msg": "field required",
      "type": "value_error.missing"
    }
  ]
}
```

## Example Usage

### Create Order and Worklist Item

```bash
# Create radiology order
curl -X POST https://your-hospital-erp.com/api/radiology/orders \
  -H "Authorization: Bearer <token>" \
  -H "X-Hospital-ID: hospital-123" \
  -H "Content-Type: application/json" \
  -d '{
    "accession_number": "ACC-20250305-001",
    "patient_id": "P001",
    "patient_name": "John Doe",
    "modality": "CT",
    "priority": "URGENT"
  }'

# Get worklist for CT modality
curl -X GET "https://your-hospital-erp.com/api/radiology/worklist/CT" \
  -H "Authorization: Bearer <token>" \
  -H "X-Hospital-ID: hospital-123"
```

### Create and Sign Report

```bash
# Create report
curl -X POST https://your-hospital-erp.com/api/radiology/reports \
  -H "Authorization: Bearer <token>" \
  -H "X-Hospital-ID: hospital-123" \
  -H "Content-Type: application/json" \
  -d '{
    "patient_id": "P001",
    "patient_name": "John Doe",
    "study_instance_uid": "1.2.3.4.5.6.7.8.9",
    "report_type": "CT Abdomen",
    "findings": "Normal anatomy",
    "impression": "Within normal limits"
  }'

# Sign the report
curl -X PUT https://your-hospital-erp.com/api/radiology/reports/<report-id>/sign \
  -H "Authorization: Bearer <token>" \
  -H "X-Hospital-ID: hospital-123"
```
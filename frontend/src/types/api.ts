export interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
    details?: Record<string, unknown>;
  };
}

export interface UserResponse {
  id: string;
  email: string;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface ApiKeyResponse {
  id: string;
  project_id: string;
  name: string;
  role: "anon" | "service_role";
  key_prefix: string;
  revoked_at: string | null;
  created_at: string;
  plaintext_key?: string;
}

export interface ProjectResponse {
  id: string;
  owner_id: string;
  name: string;
  schema_name: string;
  created_at: string;
  api_keys: ApiKeyResponse[];
}

export interface ColumnMetadata {
  name: string;
  data_type: string;
  is_nullable: boolean;
}

export interface TableMetadata {
  name: string;
  columns: ColumnMetadata[];
}

export interface RestListResponse {
  data: Record<string, unknown>[];
  total: number;
  limit: number;
  offset: number;
}

export interface SqlExecuteResponse {
  rows: Record<string, unknown>[];
  row_count: number;
  command: string | null;
}

export interface RlsPolicyResponse {
  policyname: string;
  cmd: string;
  qual: string | null;
  with_check: string | null;
}

export interface BucketResponse {
  id: string;
  project_id: string;
  name: string;
  is_public: boolean;
  created_at: string;
}

export interface ObjectInfo {
  key: string;
  size: number;
  last_modified: string | null;
}

export interface SignUrlResponse {
  signed_url: string;
  expires_in: number;
}

export interface FunctionResponse {
  id: string;
  project_id: string;
  name: string;
  code: string;
  created_at: string;
  updated_at: string;
}

export interface SecretMetadataResponse {
  key: string;
  updated_at: string;
}

export interface FunctionInvokeResponse {
  result: unknown;
  duration_ms: number;
}

export interface JobResponse {
  id: string;
  project_id: string;
  job_type: string;
  payload: Record<string, unknown>;
  status: string;
  attempts: number;
  max_attempts: number;
  last_error: string | null;
  result: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface CronResponse {
  id: string;
  project_id: string;
  name: string;
  schedule: string;
  job_type: string;
  payload: Record<string, unknown>;
  enabled: boolean;
  created_at: string;
}

export interface ActivityLogResponse {
  id: string;
  project_id: string;
  category: string;
  status: string;
  message: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface AiSchemaResponse {
  sql: string;
  applied: boolean;
}

export interface AiRlsResponse {
  name: string;
  command: string;
  using_expr: string | null;
  with_check_expr: string | null;
}

export interface AiOptimizeResponse {
  explain_plan: Record<string, unknown>[];
  recommendations: string;
}

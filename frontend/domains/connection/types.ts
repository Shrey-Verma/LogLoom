
export interface Connection {
  id: string
  user_id: string
  name: string
  connection_provider: string
  provider_data: Record<string, unknown>
  created_at: string | null
  updated_at: string | null
}

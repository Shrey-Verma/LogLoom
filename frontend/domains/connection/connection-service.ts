import { Connection } from '@/domains/connection/types'
import { get, post, put } from '@/domains/base/service/api-calls'
import { v4 as uuidv4 } from 'uuid'
import { Session } from '@supabase/supabase-js'


export const getUserConnections = async (session: Session): Promise<Connection[]> => {
  const response = await get<Connection[]>('/connections', { session })
  return response
}

export const getConnection = async (connectionId: string): Promise<Connection> => {
  const response = await get<Connection>(`/connections/${connectionId}`)
  return response
}

export const getGithubConnectionByUser = async (session: Session): Promise<Connection> => {
  const response = await getUserConnections(session)

  const githubConnection = response.find((connection) => connection.connection_provider === 'github')
  if (!githubConnection) {
    throw new Error('No GitHub connection found')
  }
  return githubConnection
}

export const createConnection = async (connectionData: Omit<Connection, 'id'>, session: Session): Promise<Connection> => {  
  const connectionWithId = {
    id: uuidv4(),
    ...connectionData,
  }

  const response = await post<Connection>('/connections', { body: connectionWithId, session })
  return response
}

export const updateConnection = async (connectionId: string, connectionData: Partial<Connection>, session: Session): Promise<Connection> => {
  const response = await put<Connection>(`/connections/${connectionId}`, { body: connectionData, session }, {})
  return response
}
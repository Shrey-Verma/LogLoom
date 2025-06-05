import { User } from '@/domains/user/types'
import { get, post } from '@/domains/base/service/api-calls'
import { Session } from '@supabase/supabase-js'
/**
 * Create a new user from the current authenticated session.
 * The backend will retrieve the user information from Supabase auth
 * and create a new user record in the database.
 * @returns The created user
 */
export const createUser = async (session: Session | null): Promise<User> => {  
  
  const response = await post<User>(
    '/users',        
    {
      session: session
    }    
  )

  return response
}

/**
 * Get a user by their ID.
 * @param userId The UUID of the user to retrieve
 * @returns The user if found
 */
export const getUser = async (userId: string, session: Session | null): Promise<User> => {
  const response = await get<User>(`/users/${userId}`, {
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${session?.access_token}`,
    },
  })
  return response
}

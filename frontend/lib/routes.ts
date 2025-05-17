type Route = {
    path: string
    description: string
  }
  
  enum ROUTE_KEYS {
    HOME = 'HOME',
    AUTH_LOGIN = 'AUTH_LOGIN',
    PRIVACY = 'PRIVACY',
    TERMS = 'TERMS',
  }
  
  export const FRAMER_BASE_URL = 'https://www.bonsol.ai'
  
  export const ROUTES: Record<ROUTE_KEYS, Route> = {
    HOME: {
      path: FRAMER_BASE_URL,
      description: 'Home',
    },
    AUTH_LOGIN: {
      path: '/signin',
      description: 'Login',
    },
    PRIVACY: {
      path: FRAMER_BASE_URL + '/privacy',
      description: 'Privacy',
    },
    TERMS: {
      path: FRAMER_BASE_URL + '/terms-of-service',
      description: 'Terms',
    },      
  }
  
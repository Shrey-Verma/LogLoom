import { ROUTES } from '@/lib/routes'
import type { MetadataRoute } from 'next'

export default function sitemap(): MetadataRoute.Sitemap {
  const {
    HOME,    
    PRIVACY,
    TERMS,
  } = ROUTES

  const highPriorityArray = [
    HOME,
  ]

  const lowPriorityArray = [PRIVACY, TERMS]

  const highPriorityRoutesArray: MetadataRoute.Sitemap = highPriorityArray.map(
    (route) => ({
      url: route.path,
      lastModified: new Date(),
      changeFrequency: 'weekly',
      priority: 1.0,
    }),
  )

  const lowPriorityRoutesArray: MetadataRoute.Sitemap = lowPriorityArray.map(
    (route) => ({
      url: route.path,
      lastModified: new Date(),
      changeFrequency: 'weekly',
      priority: 0.4,
    }),
  )

  return [
    ...highPriorityRoutesArray,
    ...lowPriorityRoutesArray,
  ]
}

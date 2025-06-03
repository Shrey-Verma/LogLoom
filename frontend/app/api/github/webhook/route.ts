import { NextRequest, NextResponse } from 'next/server'

export async function POST(request: NextRequest) {
  try {
    // Get the raw body
    const body = await request.text()
    
    // Get headers
    const headers = Object.fromEntries(request.headers.entries())
    
    // Log the webhook data
    console.log('=== GitHub Webhook Received ===')
    console.log('Headers:', JSON.stringify(headers, null, 2))
    console.log('Body:', body)
    console.log('================================')
    
    // Parse JSON if possible
    let parsedBody
    try {
      parsedBody = JSON.parse(body)
      console.log('Parsed Body:', JSON.stringify(parsedBody, null, 2))
    } catch (e) {
      console.log('Could not parse body as JSON', e)
    }
    
    return NextResponse.json({ 
      message: 'Webhook received successfully',
      timestamp: new Date().toISOString()
    }, { status: 200 })
    
  } catch (error) {
    console.error('Error processing webhook:', error)
    return NextResponse.json({ 
      error: 'Internal server error' 
    }, { status: 500 })
  }
}

export async function GET() {
  return NextResponse.json({ 
    message: 'GitHub webhook endpoint is active' 
  }, { status: 200 })
}


import api from './api'

export async function getDashboardData() {
  const [pointsResult, impactResult] = await Promise.allSettled([
    api.get('/api/green-points/balance'),
    api.get('/api/environmental-impact/summary')
  ])

  return {
    points: pointsResult.status === 'fulfilled'
      ? pointsResult.value.data
      : null,

    impact: impactResult.status === 'fulfilled'
      ? impactResult.value.data
      : null,

    errors: {
      points: pointsResult.status === 'rejected',
      impact: impactResult.status === 'rejected'
    }
  }
}

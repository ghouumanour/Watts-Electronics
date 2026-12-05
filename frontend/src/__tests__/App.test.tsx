import { describe, it, expect } from 'vitest'
import React, { act } from 'react'
import { createRoot } from 'react-dom/client'
import { LoginView } from '../components/LoginView'
import { DashboardTab } from '../components/DashboardTab'
import { AlertsTab } from '../components/AlertsTab'

;(globalThis as unknown as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true
;(globalThis as unknown as { ResizeObserver?: unknown }).ResizeObserver = class ResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
}

describe('Watts AI Copilot Frontend Components', () => {
  it('renders LoginView with Demo isolation notice', async () => {
    const container = document.createElement('div')
    document.body.appendChild(container)
    const root = createRoot(container)
    await act(async () => {
      root.render(React.createElement(LoginView, { onSuccess: () => {} }))
    })
    expect(container.textContent).toContain('Watts AI Copilot')
    expect(container.textContent).toContain('Données 100 % synthétiques')
    expect(container.querySelector('button[type="submit"]')?.textContent).toContain('Se connecter au Demo')
    await act(async () => {
      root.unmount()
    })
    container.remove()
  })

  it('renders DashboardTab KPIs and inspection row without crashing', async () => {
    const container = document.createElement('div')
    document.body.appendChild(container)
    const root = createRoot(container)
    await act(async () => {
      root.render(
        React.createElement(DashboardTab, {
          kpis: {
            total_inspections: 1200,
            distinct_products: 20,
            conforming_count: 1000,
            defective_count: 200,
            failure_rate_pct: 16.67,
            ml_predicted_defective_count: 210,
            ml_positive_rate_pct: 17.5,
            avg_failure_probability: 0.22,
            avg_temperature_c: 62.4,
            avg_vibration_mms: 2.5,
            avg_solder_quality: 83.2,
            active_alerts_count: 3,
          },
          trends: [],
          anomalies: { by_anomaly_type: [], by_severity: [], by_category: [] },
          products: {
            page: 1,
            page_size: 12,
            total: 1,
            items: [
              {
                inspection_id: 42,
                product_id: 1,
                sku: 'WE-DEMO-001',
                product_name: 'Module Puissance PM-120',
                category: 'Power Modules',
                line_code: 'LINE-B',
                inspected_at: '2026-12-01T10:00:00',
                temperature_c: 78.2,
                vibration_mms: 4.1,
                voltage_v: 230.5,
                current_a: 10.2,
                humidity_pct: 45,
                cycle_time_sec: 46,
                solder_quality_score: 70,
                ambient_noise_db: 73,
                operating_hours: 1200,
                maintenance_age_days: 40,
                status: 'DEFAILLANT',
                is_defective: true,
                anomaly_type: 'THERMAL_DRIFT',
                severity: 'HIGH',
                failure_probability: 0.84,
                predicted_defective: true,
                risk_level: 'CRITICAL',
              },
            ],
          },
          filterOptions: {
            categories: ['Power Modules'],
            lines: [{ line_code: 'LINE-B', line_name: 'Ligne B' }],
          },
          filters: {
            category: '',
            line_code: '',
            status: '',
            min_risk: null,
            days: null,
            predicted_only: false,
            search: '',
          },
          page: 1,
          loading: false,
          onChangeFilters: () => {},
          onResetFilters: () => {},
          onPageChange: () => {},
          onRefresh: () => {},
          onInspectShap: () => {},
          onOpenWhatIf: () => {},
        })
      )
    })
    expect(container.textContent).toContain('1200')
    expect(container.textContent).toContain('16.67%')
    expect(container.textContent).toContain('WE-DEMO-001')
    expect(container.textContent).toContain('SHAP')
    expect(container.textContent).toContain('What-if')
    await act(async () => {
      root.unmount()
    })
    container.remove()
  })

  it('renders AlertsTab distinguishing anomaly types', async () => {
    const container = document.createElement('div')
    document.body.appendChild(container)
    const root = createRoot(container)
    await act(async () => {
      root.render(
        React.createElement(AlertsTab, {
          alerts: [
            {
              id: 1,
              alert_code: 'ALT-DRIFT-TEMP-LINE-B',
              alert_type: 'SENSOR_DRIFT',
              severity: 'HIGH',
              category: null,
              line_code: 'LINE-B',
              title: 'Dérive statistique thermique',
              description: 'Température moyenne en hausse',
              justification: 'Anomalie statistique de capteur',
              metric_value: 71.2,
              threshold_value: 66.0,
              is_acknowledged: false,
              detected_at: '2026-12-05T10:00:00',
            },
          ],
          userRole: 'demo_viewer',
          onRefresh: () => {},
          onAck: () => {},
          ackError: null,
        })
      )
    })
    expect(container.textContent).toContain('ALT-DRIFT-TEMP-LINE-B')
    expect(container.textContent).toContain('SENSOR_DRIFT')
    await act(async () => {
      root.unmount()
    })
    container.remove()
  })
})

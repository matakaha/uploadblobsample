// Main Bicep template — deploys monitoring and web app resources
targetScope = 'resourceGroup'

@description('Azure region for all resources')
param location string = 'japaneast'

@description('Azure region for Web App (if different from monitoring resources)')
param webAppLocation string = location

@description('Web App name')
param webAppName string = 'matakahauploadsample'

@description('Entra ID App Registration Client ID')
@secure()
param entraClientId string

@description('Entra ID Tenant ID')
param entraTenantId string

// Monitoring (Log Analytics + Application Insights)
module monitoring 'modules/monitoring.bicep' = {
  params: {
    location: location
    baseName: webAppName
  }
}

// Web App (App Service Plan + Web App + Easy Auth + Diagnostics)
module webapp 'modules/webapp.bicep' = {
  params: {
    location: webAppLocation
    webAppName: webAppName
    entraClientId: entraClientId
    entraTenantId: entraTenantId
    appInsightsConnectionString: monitoring.outputs.appInsightsConnectionString
    logAnalyticsWorkspaceId: monitoring.outputs.logAnalyticsWorkspaceId
  }
}

@description('Web App Managed Identity principal ID — use this for role assignments')
output webAppPrincipalId string = webapp.outputs.webAppPrincipalId

@description('Web App URL')
output webAppUrl string = 'https://${webapp.outputs.webAppHostname}'

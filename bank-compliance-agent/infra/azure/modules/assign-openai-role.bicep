targetScope = 'resourceGroup'

@description('Azure OpenAI account name that receives the RBAC assignment.')
param azureOpenAiAccountName string

@description('Principal ID of the managed identity that needs inference access.')
param principalId string

@description('Role definition ID to assign at the Azure OpenAI resource scope.')
param roleDefinitionId string

resource azureOpenAiAccount 'Microsoft.CognitiveServices/accounts@2024-10-01' existing = {
  name: azureOpenAiAccountName
}

resource azureOpenAiUserAssignment 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(azureOpenAiAccount.id, principalId, roleDefinitionId)
  scope: azureOpenAiAccount
  properties: {
    principalId: principalId
    roleDefinitionId: roleDefinitionId
    principalType: 'ServicePrincipal'
  }
}

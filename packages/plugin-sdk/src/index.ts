export const PLUGIN_API_VERSION = '1.1' as const

export const PLUGIN_KINDS = [
  'feature',
  'layout',
  'theme',
  'integration',
  'system',
] as const

export type PluginKind = (typeof PLUGIN_KINDS)[number]

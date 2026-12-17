export const PROTOCOL_VERSION = '1.1' as const

export const SCHEMA_IDS = {
  pluginManifest: 'urn:quest-cms:schema:plugin-manifest:1.1',
  pageSchema: 'urn:quest-cms:schema:page-schema:1.1',
  widgetDefinition: 'urn:quest-cms:schema:widget-definition:1.1',
  layoutDefinition: 'urn:quest-cms:schema:layout-definition:1.1',
  themeDefinition: 'urn:quest-cms:schema:theme-definition:1.1',
  templateManifest: 'urn:quest-cms:schema:template-manifest:1.1',
} as const

export type SchemaName = keyof typeof SCHEMA_IDS

export type SchemaId = (typeof SCHEMA_IDS)[SchemaName]

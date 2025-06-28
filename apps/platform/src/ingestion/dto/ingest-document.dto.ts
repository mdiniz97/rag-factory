import { ApiProperty } from '@nestjs/swagger';

export class IngestDocumentDto {
  @ApiProperty({
    description: 'The text content to ingest',
    example: 'The quick brown fox jumps over the lazy dog.',
  })
  content: string;

  @ApiProperty({
    description: 'Optional metadata associated with the document',
    example: { source: 'wiki', author: 'John Doe' },
    required: false,
  })
  metadata?: Record<string, any>;
}

import { ApiProperty } from '@nestjs/swagger';

export class QueryDto {
  @ApiProperty({
    description: 'The natural language query',
    example: 'What does the fox do?',
  })
  query: string;
}

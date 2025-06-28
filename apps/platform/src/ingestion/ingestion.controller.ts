import { Controller, Post, Body, Param, UseGuards } from '@nestjs/common';
import { IngestionService } from './ingestion.service';
import { AuthGuard } from '../auth/auth.guard';
import { IngestDocumentDto } from './dto/ingest-document.dto';
import { ApiTags, ApiOperation, ApiBearerAuth } from '@nestjs/swagger';

@ApiTags('Ingestion')
@ApiBearerAuth()
@Controller('workspaces/:workspaceId/ingest')
@UseGuards(AuthGuard)
export class IngestionController {
  constructor(private readonly ingestionService: IngestionService) {}

  @Post()
  @ApiOperation({ summary: 'Ingest a document into the workspace' })
  async ingest(
    @Param('workspaceId') workspaceId: string,
    @Body() ingestDocumentDto: IngestDocumentDto,
  ) {
    return this.ingestionService.ingestDocument(
      workspaceId,
      ingestDocumentDto.content,
      ingestDocumentDto.metadata,
    );
  }
}

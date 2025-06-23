import { Controller, Post, Body, Param, UseGuards } from '@nestjs/common';
import { IngestionService } from './ingestion.service';
import { AuthGuard } from '../auth/auth.guard';

@Controller('workspaces/:workspaceId/ingest')
@UseGuards(AuthGuard)
export class IngestionController {
  constructor(private readonly ingestionService: IngestionService) {}

  @Post()
  async ingest(
    @Param('workspaceId') workspaceId: string,
    @Body('content') content: string,
    @Body('metadata') metadata: any,
  ) {
    return this.ingestionService.ingestDocument(workspaceId, content, metadata);
  }
}

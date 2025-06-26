import { Injectable } from '@nestjs/common';
import { InjectQueue } from '@nestjs/bull';
import type { Queue } from 'bull';

@Injectable()
export class IngestionService {
  constructor(@InjectQueue('ingestion') private ingestionQueue: Queue) {}

  async ingestDocument(workspaceId: string, content: string, metadata: any) {
    await this.ingestionQueue.add('process-document', {
      workspaceId,
      content,
      metadata,
    });
    return { status: 'queued' };
  }
}

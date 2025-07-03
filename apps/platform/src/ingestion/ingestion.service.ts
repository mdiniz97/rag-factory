import { Injectable } from '@nestjs/common';
import { InjectQueue } from '@nestjs/bull';
import type { Queue } from 'bull';
import { MinioService } from './minio.service';
import { PrismaService } from '../prisma/prisma.service';
import axios from 'axios';

@Injectable()
export class IngestionService {
  private engineUrl = process.env.ENGINE_URL || 'http://localhost:8000';

  constructor(
    private minioService: MinioService,
    private prisma: PrismaService,
  ) {}

  async ingestDocument(workspaceId: string, content: string, metadata: any) {
    // Create a text document record
    const doc = await this.prisma.document.create({
      data: {
        workspaceId,
        content,
        status: 'PENDING',
        filename: 'raw-text.txt',
        fileType: 'text/plain',
      },
    });

    // Call Python Engine
    await axios.post(`${this.engineUrl}/ingest`, {
      workspace_id: workspaceId,
      document_id: doc.id,
      content,
      metadata,
    });

    return { status: 'queued', documentId: doc.id };
  }

  async uploadDocument(workspaceId: string, file: Express.Multer.File) {
    const filename = `${workspaceId}/${Date.now()}-${file.originalname}`;
    const filePath = await this.minioService.uploadFile(
      filename,
      file.buffer,
      file.mimetype,
    );

    const doc = await this.prisma.document.create({
      data: {
        workspaceId,
        filePath,
        filename: file.originalname,
        fileType: file.mimetype,
        status: 'PENDING',
      },
    });

    // Call Python Engine
    await axios.post(`${this.engineUrl}/ingest`, {
      workspace_id: workspaceId,
      document_id: doc.id,
      file_path: filePath,
      file_type: file.mimetype,
    });

    return { status: 'queued', documentId: doc.id };
  }
}

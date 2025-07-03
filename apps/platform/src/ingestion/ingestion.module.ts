import { Module } from '@nestjs/common';
import { BullModule } from '@nestjs/bull';
import { IngestionService } from './ingestion.service';
import { IngestionController } from './ingestion.controller';
import { AuthModule } from '../auth/auth.module';
import { MinioService } from './minio.service';
import { WorkspaceModule } from '../workspace/workspace.module';

@Module({
  imports: [WorkspaceModule, AuthModule],
  providers: [IngestionService, MinioService],
  controllers: [IngestionController],
})
export class IngestionModule {}

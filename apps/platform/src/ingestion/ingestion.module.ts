import { Module } from '@nestjs/common';
import { BullModule } from '@nestjs/bull';
import { IngestionService } from './ingestion.service';
import { IngestionController } from './ingestion.controller';
import { AuthModule } from '../auth/auth.module';
import { MinioService } from './minio.service';

@Module({
  imports: [
    AuthModule,
    BullModule.registerQueue({
      name: 'ingestion',
    }),
  ],
  providers: [IngestionService, MinioService],
  controllers: [IngestionController],
})
export class IngestionModule {}

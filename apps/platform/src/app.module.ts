import { Module } from '@nestjs/common';
import { AppController } from './app.controller';
import { AppService } from './app.service';
import { PrismaModule } from './prisma/prisma.module';
import { AuthModule } from './auth/auth.module';
import { WorkspaceModule } from './workspace/workspace.module';
import { IngestionModule } from './ingestion/ingestion.module';
import { QueryModule } from './query/query.module';

@Module({
  imports: [
    PrismaModule,
    AuthModule,
    WorkspaceModule,
    IngestionModule,
    QueryModule,
  ],
  controllers: [AppController],
  providers: [AppService],
})
export class AppModule {}

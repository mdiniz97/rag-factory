import {
  Controller,
  Post,
  Body,
  Param,
  UseGuards,
  UseInterceptors,
  UploadedFile,
} from '@nestjs/common';
import { FileInterceptor } from '@nestjs/platform-express';
import { IngestionService } from './ingestion.service';
import { AuthGuard } from '../auth/auth.guard';
import { IngestDocumentDto } from './dto/ingest-document.dto';
import {
  ApiTags,
  ApiOperation,
  ApiBearerAuth,
  ApiConsumes,
  ApiBody,
} from '@nestjs/swagger';

@ApiTags('Ingestion')
@ApiBearerAuth()
@Controller('workspaces/:workspaceId/ingest')
@UseGuards(AuthGuard)
export class IngestionController {
  constructor(private readonly ingestionService: IngestionService) {}

  @Post()
  @ApiOperation({ summary: 'Ingest raw text into the workspace' })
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

  @Post('upload')
  @ApiOperation({ summary: 'Upload a file (PDF, TXT, etc.)' })
  @ApiConsumes('multipart/form-data')
  @ApiBody({
    schema: {
      type: 'object',
      properties: {
        file: {
          type: 'string',
          format: 'binary',
        },
      },
    },
  })
  @UseInterceptors(FileInterceptor('file'))
  async uploadFile(
    @Param('workspaceId') workspaceId: string,
    @UploadedFile() file: Express.Multer.File,
  ) {
    return this.ingestionService.uploadDocument(workspaceId, file);
  }
}

import { Controller, Post, Body, Param, UseGuards } from '@nestjs/common';
import { QueryService } from './query.service';
import { AuthGuard } from '../auth/auth.guard';
import { QueryDto } from './dto/query.dto';
import { ApiTags, ApiOperation, ApiBearerAuth } from '@nestjs/swagger';

@ApiTags('Query')
@ApiBearerAuth()
@Controller('workspaces/:workspaceId/query')
@UseGuards(AuthGuard)
export class QueryController {
  constructor(private readonly queryService: QueryService) {}

  @Post()
  @ApiOperation({ summary: 'Query the RAG engine' })
  async query(
    @Param('workspaceId') workspaceId: string,
    @Body() queryDto: QueryDto,
  ) {
    return this.queryService.query(workspaceId, queryDto.query);
  }
}

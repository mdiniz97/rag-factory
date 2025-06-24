import { Controller, Post, Body, Param, UseGuards } from '@nestjs/common';
import { QueryService } from './query.service';
import { AuthGuard } from '../auth/auth.guard';

@Controller('workspaces/:workspaceId/query')
@UseGuards(AuthGuard)
export class QueryController {
  constructor(private readonly queryService: QueryService) {}

  @Post()
  async query(
    @Param('workspaceId') workspaceId: string,
    @Body('query') query: string,
  ) {
    return this.queryService.query(workspaceId, query);
  }
}

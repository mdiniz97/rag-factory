import { Controller, Post, Body, Get, Param, UseGuards } from '@nestjs/common';
import { WorkspaceService } from './workspace.service';
import { AuthGuard } from '../auth/auth.guard';

@Controller('workspaces')
@UseGuards(AuthGuard)
export class WorkspaceController {
  constructor(private readonly workspaceService: WorkspaceService) {}

  @Post()
  async createWorkspace(@Body('name') name: string) {
    return this.workspaceService.createWorkspace(name);
  }

  @Get()
  async getWorkspaces() {
    return this.workspaceService.getWorkspaces();
  }

  @Get(':id')
  async getWorkspace(@Param('id') id: string) {
    return this.workspaceService.getWorkspace(id);
  }
}

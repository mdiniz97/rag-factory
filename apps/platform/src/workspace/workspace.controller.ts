import { Controller, Post, Body, Get, Param, UseGuards } from '@nestjs/common';
import { WorkspaceService } from './workspace.service';
import { AuthGuard } from '../auth/auth.guard';
import { CreateWorkspaceDto } from './dto/create-workspace.dto';
import { ApiTags, ApiOperation, ApiBearerAuth } from '@nestjs/swagger';

@ApiTags('Workspaces')
@ApiBearerAuth()
@Controller('workspaces')
@UseGuards(AuthGuard)
export class WorkspaceController {
  constructor(private readonly workspaceService: WorkspaceService) {}

  @Post()
  @ApiOperation({ summary: 'Create a new workspace' })
  async createWorkspace(@Body() createWorkspaceDto: CreateWorkspaceDto) {
    return this.workspaceService.createWorkspace(createWorkspaceDto.name);
  }

  @Get()
  @ApiOperation({ summary: 'List all workspaces' })
  async getWorkspaces() {
    return this.workspaceService.getWorkspaces();
  }

  @Get(':id')
  @ApiOperation({ summary: 'Get a workspace by ID' })
  async getWorkspace(@Param('id') id: string) {
    return this.workspaceService.getWorkspace(id);
  }
}

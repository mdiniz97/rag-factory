import {
  Controller,
  Post,
  Body,
  Get,
  Param,
  UseGuards,
  Req,
  NotFoundException,
} from '@nestjs/common';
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
  async createWorkspace(
    @Body() createWorkspaceDto: CreateWorkspaceDto,
    @Req() req: any,
  ) {
    return this.workspaceService.createWorkspace(
      createWorkspaceDto.name,
      req.service.id,
    );
  }

  @Get()
  @ApiOperation({ summary: 'List all workspaces' })
  async getWorkspaces(@Req() req: any) {
    return this.workspaceService.getWorkspaces(req.service.id);
  }

  @Get(':id')
  @ApiOperation({ summary: 'Get a workspace by ID' })
  async getWorkspace(@Param('id') id: string, @Req() req: any) {
    const workspace = await this.workspaceService.getWorkspace(
      id,
      req.service.id,
    );
    if (!workspace) {
      throw new NotFoundException('Workspace not found or access denied');
    }
    return workspace;
  }
}

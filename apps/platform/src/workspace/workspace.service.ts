import { Injectable } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';

@Injectable()
export class WorkspaceService {
  constructor(private prisma: PrismaService) {}

  async createWorkspace(name: string) {
    return this.prisma.workspace.create({
      data: {
        name,
      },
    });
  }

  async getWorkspaces() {
    return this.prisma.workspace.findMany();
  }

  async getWorkspace(id: string) {
    return this.prisma.workspace.findUnique({
      where: { id },
    });
  }
}

import { Injectable } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';

@Injectable()
export class WorkspaceService {
  constructor(private prisma: PrismaService) {}

  async createWorkspace(name: string, serviceTokenId: string) {
    return this.prisma.workspace.create({
      data: {
        name,
        serviceTokens: {
          connect: { id: serviceTokenId },
        },
      },
    });
  }

  async getWorkspaces(serviceTokenId: string) {
    return this.prisma.workspace.findMany({
      where: {
        serviceTokens: {
          some: { id: serviceTokenId },
        },
      },
    });
  }

  async getWorkspace(id: string, serviceTokenId: string) {
    return this.prisma.workspace.findFirst({
      where: {
        id,
        serviceTokens: {
          some: { id: serviceTokenId },
        },
      },
    });
  }
}

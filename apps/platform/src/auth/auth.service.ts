import { Injectable, UnauthorizedException } from '@nestjs/common';
import { PrismaService } from '../prisma/prisma.service';

@Injectable()
export class AuthService {
  constructor(private prisma: PrismaService) {}

  async validateToken(token: string) {
    const serviceToken = await this.prisma.serviceToken.findUnique({
      where: { token },
    });

    if (!serviceToken) {
      throw new UnauthorizedException('Invalid service token');
    }

    return serviceToken;
  }

  async createToken(name: string) {
    // Simple random token generation for now
    const token = `sk_${Math.random().toString(36).substring(2)}${Math.random().toString(36).substring(2)}`;
    return this.prisma.serviceToken.create({
      data: {
        name,
        token,
      },
    });
  }
}

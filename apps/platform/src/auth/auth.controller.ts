import { Controller, Post, Body } from '@nestjs/common';
import { AuthService } from './auth.service';
import { CreateTokenDto } from './dto/create-token.dto';
import { ApiTags, ApiOperation, ApiResponse } from '@nestjs/swagger';

@ApiTags('Auth')
@Controller('auth')
export class AuthController {
  constructor(private readonly authService: AuthService) {}

  @Post('token')
  @ApiOperation({ summary: 'Generate a new service token' })
  @ApiResponse({
    status: 201,
    description: 'The token has been successfully created.',
  })
  async createToken(@Body() createTokenDto: CreateTokenDto) {
    return this.authService.createToken(createTokenDto.name);
  }
}

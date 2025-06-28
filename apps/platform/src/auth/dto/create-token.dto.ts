import { ApiProperty } from '@nestjs/swagger';

export class CreateTokenDto {
  @ApiProperty({
    description: 'The name of the service requesting the token',
    example: 'billing-service',
  })
  name: string;
}

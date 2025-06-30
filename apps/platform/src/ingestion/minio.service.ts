import { Injectable } from '@nestjs/common';
import * as Minio from 'minio';

@Injectable()
export class MinioService {
  private minioClient: Minio.Client;
  private bucketName = 'rag-documents';

  constructor() {
    this.minioClient = new Minio.Client({
      endPoint: 'localhost',
      port: 9000,
      useSSL: false,
      accessKey: 'minioadmin',
      secretKey: 'minioadmin',
    });
    this.ensureBucket();
  }

  private async ensureBucket() {
    const exists = await this.minioClient.bucketExists(this.bucketName);
    if (!exists) {
      await this.minioClient.makeBucket(this.bucketName);
    }
  }

  async uploadFile(filename: string, buffer: Buffer, mimetype: string) {
    await this.minioClient.putObject(
      this.bucketName,
      filename,
      buffer,
      undefined,
      {
        'Content-Type': mimetype,
      },
    );
    return `${this.bucketName}/${filename}`;
  }

  async getFileUrl(filename: string) {
    return await this.minioClient.presignedGetObject(this.bucketName, filename);
  }
}

import { Test, TestingModule } from '@nestjs/testing';
import { IngestionService } from './ingestion.service';
import { getQueueToken } from '@nestjs/bull';
import { MinioService } from './minio.service';
import { PrismaService } from '../prisma/prisma.service';

describe('IngestionService', () => {
  let service: IngestionService;
  let queueMock: any;
  let minioMock: any;
  let prismaMock: any;

  beforeEach(async () => {
    queueMock = {
      add: jest.fn(),
    };
    minioMock = {
      uploadFile: jest.fn().mockResolvedValue('bucket/file.txt'),
    };
    prismaMock = {
      document: {
        create: jest.fn().mockResolvedValue({ id: 'doc-123' }),
      },
    };

    const module: TestingModule = await Test.createTestingModule({
      providers: [
        IngestionService,
        {
          provide: getQueueToken('ingestion'),
          useValue: queueMock,
        },
        {
          provide: MinioService,
          useValue: minioMock,
        },
        {
          provide: PrismaService,
          useValue: prismaMock,
        },
      ],
    }).compile();

    service = module.get<IngestionService>(IngestionService);
  });

  it('should be defined', () => {
    expect(service).toBeDefined();
  });

  it('should upload document and add to queue', async () => {
    const file = {
      originalname: 'test.txt',
      buffer: Buffer.from('test'),
      mimetype: 'text/plain',
    } as any;

    const result = await service.uploadDocument('workspace-1', file);

    expect(minioMock.uploadFile).toHaveBeenCalled();
    expect(prismaMock.document.create).toHaveBeenCalled();
    expect(queueMock.add).toHaveBeenCalledWith(
      'process-document',
      expect.objectContaining({
        workspaceId: 'workspace-1',
        documentId: 'doc-123',
      }),
    );
    expect(result).toEqual({ status: 'queued', documentId: 'doc-123' });
  });
});

import { Injectable, InternalServerErrorException } from '@nestjs/common';
import axios from 'axios';

@Injectable()
export class QueryService {
  private engineUrl = process.env.ENGINE_URL || 'http://localhost:8000';

  async query(workspaceId: string, query: string) {
    try {
      const response = await axios.post(`${this.engineUrl}/query`, {
        workspace_id: workspaceId,
        query,
      });
      return response.data;
    } catch (error) {
      throw new InternalServerErrorException('Failed to query RAG engine');
    }
  }
}

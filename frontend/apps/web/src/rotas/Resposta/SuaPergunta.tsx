import { Text } from '@bula-clara/ui';

export function SuaPergunta({ pergunta }: { pergunta: string }) {
  return (
    <div className="flex flex-col gap-1">
      <Text variante="rotulo">Sua pergunta</Text>
      <Text>“{pergunta}”</Text>
    </div>
  );
}
